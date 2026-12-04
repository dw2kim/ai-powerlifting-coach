"""Compute the weekly training review numbers from the Hevy log.

Everything here is deterministic — the Hevy session JSON (source of truth) plus the
block plan in brain/current-block.json. The coach-voice narrative is written
separately (narrate.py) from this blob; the chart is drawn from it (render_chart.py).

Produces, for the current block + week:
  - block/week geometry and a data-readiness check (did the expected days get logged?)
  - this week's Big-5 top working sets (load x reps @rpe, e1RM) + plan + RPE-cap flags
  - this week's accessories (planned vs logged)
  - the week's next-day back checks: compliance, escalation, injection-week comparison
  - block-to-date e1RM per Big-5 per week (drives the chart trend lines)
  - a long-term e1RM series per Big-5 (drives the cross-block progress panel)

CLI: `python -m scripts.review.weekly_metrics [--date YYYY-MM-DD] [--bw 180]`
prints the blob as JSON.
"""
from __future__ import annotations

import argparse
import glob
import json
import re
from datetime import date as date_cls, timedelta
from pathlib import Path

from ..hevy.block_report import (
    DEFAULT_BW,
    KG_TO_LBS,
    LIFTS,
    REPO_ROOT,
    SESSIONS_DIR,
    e1rm,
)
from ..hevy.exercise_map import OVERRIDES, Resolver, _normalize
from .back_checks import summary as back_check_summary

BLOCK_JSON = REPO_ROOT / "brain" / "current-block.json"

# The Big-5 primaries, in coaching priority order, by the template id the athlete
# actually logs under (same ids as block_report.LIFTS). is_bw → add bodyweight.
PRIMARIES = [
    ("squat", "Low-bar Squat", "57e29496-c8d7-4f8b-9bca-d1401504cbc8", False),
    ("bench", "Comp Bench", "d8218be2-977f-4000-ac42-66cb11986863", False),
    ("sumo", "Sumo Deadlift", "D20D7BBE", False),
    ("wpu", "Weighted Pull-up", "729237D1", True),
    ("dip", "Weighted Dip", "10347BAC", True),
]
# Plan lookup: primary key → the exercise `name` used in current-block.json prescriptions.
PLAN_NAME = {
    "squat": "Low-bar Squat",
    "bench": "Comp Bench",
    "sumo": "Sumo Deadlift",
    "wpu": "Weighted Pull-up",
    "dip": "Weighted Dip",
}
PRIMARY_NAMES = {name for _, name, _, _ in PRIMARIES}

# Canonical training-day → weekday (Mon=0). D1 Mon · D2 Tue · D3 Thu · D4 Fri.
# Authoritative per current-block.md (commit 960b05e); the JSON `days` weekday field
# is advisory. D4 occasionally slips to Saturday — handled in _label_for_weekday.
DAY_WEEKDAY = {"D1": 0, "D2": 1, "D3": 3, "D4": 4}

# Every weekend make-up routine is titled with this, and a workout started from it keeps
# the title. That is how the log tells a home make-up from a gym session.
MAKEUP_TITLE_PREFIX = "Make-up"


def _load_block() -> dict:
    return json.loads(BLOCK_JSON.read_text())


def _safe_resolver():
    """Return a name→template_id lookup. Falls back to a no-op (returns None) if the
    template cache is missing, so accessory matching degrades gracefully."""
    try:
        resolver = Resolver()
    except Exception:
        return lambda name: None

    def resolve(name: str):
        try:
            return resolver.resolve(name)
        except KeyError:
            return None

    return resolve


def _index_exercises(sessions: list[dict]) -> list[dict]:
    """Flatten a window's exercises with normalized title, tokens, template id, and
    session date attached — the lookup table the accessory matcher walks."""
    index = []
    for w in sessions:
        date = (w.get("start_time") or "")[:10]
        for ex in w.get("exercises", []):
            title = ex.get("title") or ""
            ex = {**ex, "_date": date}
            index.append({
                "title_norm": _normalize(title),
                "tokens": set(_normalize(title).split()),
                "tid": ex.get("exercise_template_id"),
                "ex": ex,
            })
    return index


def _match_all(name: str, index: list[dict], resolver) -> list[dict]:
    """Every logged exercise for an accessory name, at the first priority level that hits:
    exact title (raw name), exact title (OVERRIDES alias), template id, then strict
    token-subset. The Friday make-up counts sets across all of them."""
    name_norm = _normalize(name)
    alias_norm = _normalize(OVERRIDES.get(name_norm, ""))
    tid = resolver(name)
    name_tokens = set(name_norm.split())
    levels = [
        lambda e: e["title_norm"] == name_norm,
        lambda e: bool(alias_norm) and e["title_norm"] == alias_norm,
        lambda e: bool(tid) and e["tid"] == tid,
        lambda e: bool(name_tokens) and name_tokens.issubset(e["tokens"]),
    ]
    for hit in levels:
        found = [entry["ex"] for entry in index if hit(entry)]
        if found:
            return found
    return []


def _match_accessory(name: str, index: list[dict], resolver) -> dict | None:
    """Find the logged exercise for an accessory name — the first of `_match_all`."""
    found = _match_all(name, index, resolver)
    return found[0] if found else None


BLANK_RPE_FLOOR = 5.0  # Hevy's RPE ladder starts at 6, so a set he couldn't rate reads as @5


def effective_rpes(sets: list[dict]) -> list[tuple[float | None, str]]:
    """Per working set: (rpe, source), reading blanks the way the athlete logs (`blank-rpe`).

    - "logged":  he entered it.
    - "carried": blank, at the same load as rated sets. A missed tap, so it takes the last
                 logged RPE, or for a leading blank the next one.
    - "floor":   @5 or less. Either no set of the exercise is rated, or it's a blank backoff
                 (lighter than a rated set). He rates his backoffs, so a blank one was too easy
                 to rate on Hevy's 6-and-up ladder.
    """
    work = [s for s in sets if s.get("type") != "warmup"]
    logged = [s.get("rpe") for s in work]
    if all(r is None for r in logged):
        return [(BLANK_RPE_FLOOR, "floor") for _ in work]
    top_rated = max((s.get("weight_kg") or 0) for s in work if s.get("rpe") is not None)
    out: list[tuple[float | None, str]] = []
    last = None
    for i, (s, r) in enumerate(zip(work, logged)):
        if r is not None:
            last = r
            out.append((r, "logged"))
        elif (s.get("weight_kg") or 0) < top_rated:
            out.append((BLANK_RPE_FLOOR, "floor"))
        elif last is not None:
            out.append((last, "carried"))
        else:
            nxt = next(x for x in logged[i:] if x is not None)
            out.append((nxt, "carried"))
    return out


def _best_working_set(ex: dict, is_bw: bool, bw: float) -> dict | None:
    """Heaviest non-warmup set in an exercise block, by e1RM. Its RPE is the effective one
    (`effective_rpes`), with `rpe_src` saying whether it was logged, carried or the floor."""
    best = None
    eff = iter(effective_rpes(ex.get("sets", [])))
    for s in ex.get("sets", []):
        if s.get("type") == "warmup":
            continue
        rpe, src = next(eff)
        wt, reps = s.get("weight_kg"), s.get("reps")
        if wt is None or reps is None or reps == 0:
            continue
        lbs = round(wt * KG_TO_LBS, 1)
        total = lbs + bw if is_bw else lbs
        est = e1rm(total, reps)
        cand = {
            "added_lb": lbs,
            "reps": reps,
            "rpe": rpe,
            "rpe_src": src,
            "e1rm": round(est, 1),
            "is_bw": is_bw,
        }
        if best is None or cand["e1rm"] > best["e1rm"]:
            best = cand
    return best


def is_makeup_session(workout: dict) -> bool:
    """A weekend make-up workout (scripts/review/weekend_makeup.py), by its routine title."""
    return (workout.get("title") or "").startswith(MAKEUP_TITLE_PREFIX)


def _sessions_in(start: str, end: str) -> list[dict]:
    """The window's gym sessions. Weekend make-ups are left out: a Saturday make-up must
    not fold into D4 as the Friday slip, and a home dumbbell load must never anchor a gym
    prescription (`equipment-fallbacks`: never blend a fallback's load into the median)."""
    out = []
    for p in glob.glob(str(SESSIONS_DIR / "*.json")):
        w = json.load(open(p))
        st = (w.get("start_time") or "")[:10]
        if start <= st <= end and not is_makeup_session(w):
            out.append(w)
    out.sort(key=lambda w: w.get("start_time") or "")
    return out


def _best_for_template(sessions: list[dict], tid: str, is_bw: bool, bw: float) -> dict | None:
    """Best working set for a template id across a set of sessions, with the date
    and the athlete's exercise note attached."""
    best = None
    for w in sessions:
        date = (w.get("start_time") or "")[:10]
        for ex in w.get("exercises", []):
            if ex.get("exercise_template_id") != tid:
                continue
            bs = _best_working_set(ex, is_bw, bw)
            if bs and (best is None or bs["e1rm"] > best["e1rm"]):
                best = {**bs, "date": date, "notes": (ex.get("notes") or "").strip()}
    return best


def _label_for_weekday(wd: int, taken: set) -> str | None:
    """Map a session's weekday to a D-label. Saturday (5) folds into D4 when D4
    hasn't already been logged Friday — covers the documented Fri→Sat slip."""
    label = next((d for d, w in DAY_WEEKDAY.items() if w == wd), None)
    if label is None and wd == 5 and "D4" not in taken:
        label = "D4"
    return label


def fmt_load(added_lb: float, is_bw: bool) -> str:
    return f"BW+{added_lb:g}" if is_bw else f"{added_lb:g}"


def _planned_top(block: dict, week: int, name: str, is_bw: bool, bw: float) -> dict | None:
    """The planned top set for a lift in a given week, in lbs.

    **Working sets only.** This used to take `sets[0]` outright, which was correct right up
    until `primary-warmup-ramp` landed on 2026-10-02 and put a real warm-up ramp in front of
    every Big-5 primary. From that day the "plan" read as **135×8 @None** for every barbell
    lift and **BW+1×8** for the pull-up — so `rpe_flag` had no planned RPE to compare against
    and returned "none" for every lift, every week, for the whole of B6.

    The cost was not theoretical: B6 W4's pull-up came in **@9.5 against an @8.5 cap** and the
    deterministic flag said nothing. It was only caught because the LLM narrator reads the
    prescription *notes* and spotted the cap written in prose. The rules lean on this flag
    (`accessory-effort-cap`: "the weekly review flags any accessory logged @9+ the same way it
    flags a primary"), so it has to work on its own.
    """
    for presc in block.get("prescriptions", []):
        if presc.get("week") != week:
            continue
        for ex in presc.get("exercises", []):
            if ex.get("name") != name:
                continue
            sets = [s for s in ex.get("sets", []) if s.get("type") != "warmup"]
            if not sets:
                return None
            top = sets[0]
            wt, reps = top.get("weight_kg"), top.get("reps")
            if wt is None:
                return None
            lbs = round(wt * KG_TO_LBS, 1)
            return {
                "added_lb": lbs,
                "reps": reps,
                "rpe": top.get("rpe"),
                "is_bw": is_bw,
                "notes": (ex.get("notes") or "").strip(),
            }
    return None


def geometry(block: dict, today: date_cls) -> dict:
    """Block week number, this week's Mon–Sun window, and which days are expected
    to be done by `today`."""
    weeks = block.get("weeks", 0)
    start = block.get("start_date")
    if not start:
        raise ValueError("current-block.json missing start_date (W1 Monday).")
    start_d = date_cls.fromisoformat(start)
    days_elapsed = (today - start_d).days
    week_no = max(1, min(weeks, days_elapsed // 7 + 1))
    week_mon = start_d + timedelta(days=(week_no - 1) * 7)
    week_sun = week_mon + timedelta(days=6)
    # Only the days this week actually prescribes. A travel or deload week that drops
    # sessions (B5 W6 runs D1 + D2 only) must not report the dropped days as missed. A week
    # with no prescriptions at all falls back to the full split.
    planned = {p.get("day") for p in block.get("prescriptions", []) if p.get("week") == week_no}
    days = [d for d in DAY_WEEKDAY if d in planned] or list(DAY_WEEKDAY)
    expected = [d for d in days if DAY_WEEKDAY[d] <= today.weekday()] \
        if week_mon <= today <= week_sun else days
    return {
        "block_id": block.get("block_id"),
        "weeks": weeks,
        "week_no": week_no,
        "week_start": week_mon.isoformat(),
        "week_end": week_sun.isoformat(),
        "expected_days": expected,
    }


# A workout started from a block routine keeps its title, "W3-D4 Sumo ...". That names the day
# outright, which the weekday can't when a week moves a day (B8 W3 trains D4 on a Wednesday).
_ROUTINE_DAY = re.compile(r"^W\d+-([A-Z]\d+)\b")


def _label_from_title(title: str | None) -> str | None:
    """The day label a routine-started workout names, or None when the title names none."""
    m = _ROUTINE_DAY.match(title or "")
    return m.group(1) if m else None


def readiness(week_sessions: list[dict], expected_days: list[str]) -> dict:
    """Which expected training days have a logged session, and how any blank top-set RPE was read.

    The routine title wins over the weekday. A title naming a day outside the split (an
    optional travel session, F1/F2) maps to nothing: it is neither a training day nor missing."""
    taken: set = set()
    by_label: dict[str, str] = {}
    for w in week_sessions:
        wd = date_cls.fromisoformat((w.get("start_time") or "")[:10]).weekday()
        titled = _label_from_title(w.get("title"))
        if titled is not None:
            label = titled if titled in DAY_WEEKDAY else None
        else:
            label = _label_for_weekday(wd, taken)
        if label:
            taken.add(label)
            by_label[label] = (w.get("start_time") or "")[:10]
    missing = [d for d in expected_days if d not in taken]
    # A Big-5 top set logged without an RPE (`blank-rpe`). Nothing rated on the exercise = @5
    # or less ("rpe_gaps"). Other sets rated = a missed tap, read as those sets ("rpe_carried").
    rpe_gaps, rpe_carried = [], []
    for w in week_sessions:
        for ex in w.get("exercises", []):
            tid = ex.get("exercise_template_id")
            if tid not in LIFTS:
                continue
            best = _best_working_set(ex, LIFTS[tid][1], 0.0)
            if best and best["rpe_src"] == "floor":
                rpe_gaps.append(LIFTS[tid][0])
            elif best and best["rpe_src"] == "carried":
                rpe_carried.append(LIFTS[tid][0])
    return {
        "expected": expected_days,
        "logged": sorted(taken, key=lambda d: DAY_WEEKDAY[d]),
        "logged_dates": by_label,
        "missing": missing,
        "all_in": not missing,
        "rpe_gaps": sorted(set(rpe_gaps)),
        "rpe_carried": sorted(set(rpe_carried)),
    }


def _safe_back_checks(geo: dict, today: date_cls) -> dict | None:
    """Back-check blob, or None if it can't be computed. See the call site for why."""
    try:
        return back_check_summary(geo["week_start"], geo["week_end"], today.isoformat())
    except Exception as exc:  # noqa: BLE001 — resilience is the point here
        print(f"⚠️ Back-check summary failed ({exc}); section omitted from the review.")
        return None


def build_stats(today: date_cls | None = None, bw: float = DEFAULT_BW) -> dict:
    today = today or date_cls.today()
    block = _load_block()
    geo = geometry(block, today)
    week_no = geo["week_no"]
    week_sessions = _sessions_in(geo["week_start"], geo["week_end"])

    # --- This week: Big-5 actual vs plan, with RPE-cap flags ---
    big5 = []
    for key, name, tid, is_bw in PRIMARIES:
        actual = _best_for_template(week_sessions, tid, is_bw, bw)
        plan = _planned_top(block, week_no, PLAN_NAME[key], is_bw, bw)
        flag = "none"
        if actual and plan and actual.get("rpe") is not None and plan.get("rpe") is not None:
            over = actual["rpe"] - plan["rpe"]
            if over >= 1:
                flag = "hot"          # 1+ RPE over plan
            elif over >= 0.5:
                flag = "warm"         # drifting over cap
            elif actual["rpe"] <= plan["rpe"]:
                flag = "on"
        big5.append({
            "key": key, "name": name, "is_bw": is_bw,
            "actual": actual, "plan": plan, "rpe_flag": flag,
        })

    # --- This week: accessories (planned vs logged) ---
    # Athletes log some accessories under custom titles (e.g. "Paused RDL") and
    # others under Hevy stock titles. Match in priority order: raw name, the
    # OVERRIDES title, the resolved template id, then a strict token-subset — so
    # both custom and stock logging are caught without "Press" token collisions.
    week_index = _index_exercises(week_sessions)
    resolver = _safe_resolver()
    accessories = []
    seen_acc = set()
    for presc in block.get("prescriptions", []):
        if presc.get("week") != week_no:
            continue
        for ex in presc.get("exercises", []):
            name = ex.get("name", "")
            if name in PRIMARY_NAMES or name in ("Paused Low-bar Squat", "CGB"):
                continue  # primaries + tracked variants handled elsewhere
            if name in seen_acc:
                continue
            seen_acc.add(name)
            match = _match_accessory(name, week_index, resolver)
            actual = _best_working_set(match, False, bw) if match else None
            if actual:
                actual["date"] = (match.get("_date") or "")
            accessories.append({
                "name": name,
                "logged": actual is not None,
                "actual": actual,
            })

    # --- Block-to-date: best e1RM per Big-5 per week (chart trend lines) ---
    by_week = {}
    for w in range(1, week_no + 1):
        mon = date_cls.fromisoformat(block["start_date"]) + timedelta(days=(w - 1) * 7)
        sessions = _sessions_in(mon.isoformat(), (mon + timedelta(days=6)).isoformat())
        row = {}
        for key, _name, tid, is_bw in PRIMARIES:
            best = _best_for_template(sessions, tid, is_bw, bw)
            row[key] = best["e1rm"] if best else None
        by_week[w] = row

    # --- Long-term: best e1RM per Big-5 per calendar month, last ~6 months ---
    longterm = {key: [] for key, *_ in PRIMARIES}
    horizon = (today - timedelta(days=190)).isoformat()
    all_recent = _sessions_in(horizon, today.isoformat())
    monthly: dict = {key: {} for key, *_ in PRIMARIES}
    for w in all_recent:
        month = (w.get("start_time") or "")[:7]
        for key, _name, tid, is_bw in PRIMARIES:
            for ex in w.get("exercises", []):
                if ex.get("exercise_template_id") != tid:
                    continue
                bs = _best_working_set(ex, is_bw, bw)
                if bs:
                    cur = monthly[key].get(month)
                    if cur is None or bs["e1rm"] > cur:
                        monthly[key][month] = bs["e1rm"]
    for key in monthly:
        longterm[key] = [
            {"month": m, "e1rm": v} for m, v in sorted(monthly[key].items())
        ]

    return {
        "generated_for": today.isoformat(),
        "bodyweight": bw,
        "geometry": geo,
        "readiness": readiness(week_sessions, geo["expected_days"]),
        # The gate on axial progression. Compliance is scoped to this week; the
        # escalation run and the injection comparison read the whole history.
        # Best-effort, like the sync and the load reconcile: this is a reporting layer
        # over two hand-editable markdown files, and the Saturday review runs unattended.
        # A malformed row must cost the back-check section, never the whole review.
        "back_checks": _safe_back_checks(geo, today),
        "big5": big5,
        "accessories": accessories,
        "block_to_date": by_week,
        "longterm": longterm,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="Override 'today' (YYYY-MM-DD)")
    ap.add_argument("--bw", type=float, default=DEFAULT_BW)
    args = ap.parse_args()
    today = date_cls.fromisoformat(args.date) if args.date else None
    print(json.dumps(build_stats(today, args.bw), indent=2))


if __name__ == "__main__":
    main()
