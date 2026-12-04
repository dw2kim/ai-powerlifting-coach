"""The next-day back check: capture, compliance gate, and the injection comparison.

Standing order since 2026-07-22 (`sumo-back-cap`, reinforced by `masked-pain-load-cap`):
the morning after every squat or sumo session, record how the back feels — **fine /
tight / sore**. It is the only honest signal while the area is being anesthetized, and
it gates axial progression ("no check, no progression").

**By exception from 2026-12-04 (`back-check-by-exception`).** The athlete stopped sending the daily
word: the back is ~90%, the last shot is 2026-12-18 and the clinic cleared normal heavy lifting.
From that date **silence reads as `fine`**: an unlogged session is "silent", not missing, and no
longer blocks anything. He reports only `tight`, `sore` or a hard-stop symptom, and those rows
still gate and still trip the escalation.

It had zero entries across all of B4 and B5 W1 — because there was nowhere to write it.
This module is that place: `brain/back-checks.md` holds the rows, and everything here
reads them.

What it computes:
  - **compliance** — every axial session in a window, joined to its check (or flagged missing)
  - **escalation** — `sore-step-down` (FB 2026-12-05): consecutive `sore` reports step axial load
    down — 1: skip the top set · 2: back-off loads only · 3: stop heavy axial, call the clinic
  - **injection comparison** — off-week checks vs injection-week checks. Anesthetic wears
    off in hours and the local flare closes by ~72 h, so an injection-free week is a
    chemically honest read. This is the athlete's own open question — he suspects the
    shots are making things worse — and it is the reason the habit is worth having.

CLI:
    python -m scripts.review.back_checks                      # report on the current block
    python -m scripts.review.back_checks --start .. --end ..  # report on a window
    python -m scripts.review.back_checks add 2026-08-18 fine  # append a check
    python -m scripts.review.back_checks add 2026-08-14 sore --note "injection sites"
"""
from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from datetime import date as date_cls, timedelta
from pathlib import Path

from ..hevy.block_report import REPO_ROOT, load_window

CHECKS_MD = REPO_ROOT / "brain" / "back-checks.md"
INJECTIONS_MD = REPO_ROOT / "brain" / "injections.md"
BLOCK_JSON = REPO_ROOT / "brain" / "current-block.json"

# `back-check-by-exception` [FB 2026-12-04]: from this session date on, no report = fine.
BY_EXCEPTION_FROM = "2026-12-04"

# The three words the standing order uses. Nothing else is a valid status.
STATUSES = ("fine", "tight", "sore")

# The axial lifts the check follows, by the template id the athlete logs under.
AXIAL = {
    "57e29496-c8d7-4f8b-9bca-d1401504cbc8": "squat",
    "dc821ef2-2735-462c-80e8-7cce49aca94b": "squat",   # paused low-bar
    "D20D7BBE": "sumo",
    "6cee736f-103a-4757-bb8d-e10c614ba473": "sumo",    # paused sumo
}

# The same lifts by the name the block plan uses, for when the log hasn't synced yet.
# Matched EXACTLY, never by substring: "Bulgarian Split Squat" is an accessory and must
# not read as a barbell squat, which is precisely what `"squat" in name` did.
AXIAL_PLAN_NAMES = {
    "low-bar squat": "squat",
    "paused low-bar squat": "squat",
    "sumo deadlift": "sumo",
    "paused sumo deadlift": "sumo",
}

# A trigger-point injection numbs for hours and leaves local soreness for ~24-72 h.
# A check inside that window is reporting the shot, not the back.
FLARE_HOURS = 72

# Only a shot into the lower back can explain a sore lower back. The shoulder series
# (outstanding three blocks and due to land in injections.md the moment it happens) must
# never mask a back check — different structure, no referred lumbar soreness.
BACK_SITE_WORDS = ("back", "lumbar", "spine", "erector", "glute")

# Checks needed on each side before the injection comparison says anything. Three is
# not statistics — it's the floor below which one bad morning swings the whole answer.
MIN_GROUP = 3

INJ_RE = re.compile(
    r"^\|\s*(?P<date>\d{4}-\d{2}-\d{2})\s*"
    r"\|\s*(?P<status>[^|]*?)\s*"
    r"\|\s*(?P<site>[^|]*?)\s*"
    r"\|\s*(?P<agent>[^|]*?)\s*"
    r"\|\s*(?P<note>.*?)\s*\|\s*$",
    re.IGNORECASE,
)

ROW_RE = re.compile(
    r"^\|\s*(?P<date>\d{4}-\d{2}-\d{2})\s*"
    r"\|\s*(?P<lift>squat|sumo|both|unknown)\s*"
    r"\|\s*(?P<status>fine|tight|sore)\s*"
    r"\|\s*(?P<note>.*?)\s*\|\s*$",
    re.IGNORECASE,
)


@dataclass
class Check:
    """One next-day back check, keyed on the session it follows."""
    session_date: str   # the squat/sumo session; the check is the morning after
    lift: str           # squat | sumo | both
    status: str         # fine | tight | sore
    note: str = ""

    @property
    def check_date(self) -> str:
        return (date_cls.fromisoformat(self.session_date) + timedelta(days=1)).isoformat()


def load_checks(path: Path = CHECKS_MD) -> list[Check]:
    """Parse the check rows out of brain/back-checks.md. Unparseable lines are
    ignored on purpose — the file is prose plus a table, and the prose is the point."""
    if not path.exists():
        return []
    out = []
    for line in path.read_text().splitlines():
        m = ROW_RE.match(line.strip())
        if not m:
            continue
        # ROW_RE only checks the SHAPE of the date; "2026-99-99" matches it and then
        # explodes downstream. Skip a row we can't date rather than let one typo take
        # out the whole section.
        try:
            date_cls.fromisoformat(m.group("date"))
        except ValueError:
            print(f"⚠️ back-checks: skipping row with an impossible date {m.group('date')!r}")
            continue
        out.append(Check(
            session_date=m.group("date"),
            lift=m.group("lift").lower(),
            status=m.group("status").lower(),
            note=m.group("note").strip(),
        ))
    out.sort(key=lambda c: c.session_date)
    return out


def append_check(session_date: str, status: str, lift: str = "",
                 note: str = "", path: Path = CHECKS_MD) -> Check:
    """Append one check to the table, in date order. `lift` is inferred from the log
    when omitted, so the caller only has to supply the date and the word."""
    date_cls.fromisoformat(session_date)  # validate
    status = status.lower().strip()
    if status not in STATUSES:
        raise ValueError(f"status must be one of {STATUSES}, got {status!r}")
    if not lift:
        lift = _infer_lift(session_date)
    if any(c.session_date == session_date for c in load_checks(path)):
        raise ValueError(f"A check for {session_date} is already logged — edit the row instead.")

    # Collapse ALL whitespace, newlines included: a raw newline splits the row across
    # two physical lines, neither of which parses, and the check vanishes on the next
    # read while still looking present in the file.
    clean_note = " ".join(note.replace("|", "/").split())
    check = Check(session_date, lift, status, clean_note)
    row = f"| {check.session_date} | {check.lift} | {check.status} | {check.note} |"
    lines = path.read_text().splitlines() if path.exists() else []
    # Insert in date order among the existing rows; otherwise append after the header.
    idx = None
    last_row = None
    for i, line in enumerate(lines):
        m = ROW_RE.match(line.strip())
        if not m:
            continue
        last_row = i
        if m.group("date") > check.session_date:
            idx = i
            break
    if idx is None:
        idx = (last_row + 1) if last_row is not None else len(lines)
    lines.insert(idx, row)
    path.write_text("\n".join(lines) + "\n")
    return check


def _lift_from_plan(session_date: str) -> str:
    """Which axial lift the block prescribes for this date, from current-block.json.

    The Hevy log is authoritative but is only synced weekly, so the morning after a
    session it usually has nothing to say about it. The plan does — that's the point of
    having a plan. Returns "" when the date is outside the block or the day is a rest
    day, and never guesses beyond what the block actually prescribes.
    """
    if not BLOCK_JSON.exists():
        return ""
    try:
        block = json.loads(BLOCK_JSON.read_text())
        start = date_cls.fromisoformat(block["start_date"])
    except (ValueError, KeyError, json.JSONDecodeError):
        return ""
    d = date_cls.fromisoformat(session_date)
    days_in = (d - start).days
    week = days_in // 7 + 1
    if days_in < 0 or week > block.get("weeks", 0):
        return ""
    wd = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")[d.weekday()]
    split_wd = {day["label"]: day.get("weekday") for day in block.get("days", [])}
    found = set()
    for presc in block.get("prescriptions", []):
        # A prescription's own `weekday` wins: a week can move a day (B8 W3 pulls sumo on Wed).
        if presc.get("week") != week or (presc.get("weekday") or split_wd.get(presc.get("day"))) != wd:
            continue
        for ex in presc.get("exercises", []):
            lift = AXIAL_PLAN_NAMES.get(ex.get("name", "").strip().lower())
            if lift:
                found.add(lift)
    if not found:
        return ""
    return "both" if len(found) > 1 else found.pop()


def _infer_lift(session_date: str) -> str:
    """Log first (it's the truth), then the plan (it's available), then `unknown`.

    Never fatal. The lift on a row is documentation — compliance joins on the date, and
    escalation and the comparison don't read it at all — so refusing to record a check
    because the log hasn't synced yet would block capture at exactly the moment capture
    is supposed to be one word long.
    """
    from_log = {s["lift"] for s in axial_sessions(session_date, session_date)}
    if from_log:
        return "both" if len(from_log) > 1 else from_log.pop()
    return _lift_from_plan(session_date) or "unknown"


def axial_sessions(start: str, end: str) -> list[dict]:
    """Every squat/sumo session logged in the window, as {date, lift}. One row per
    (date, lift) — a day that trained both gets two."""
    out = []
    for w in load_window(start, end):
        day = (w.get("start_time") or "")[:10]
        lifts = {AXIAL[ex["exercise_template_id"]]
                 for ex in w.get("exercises", [])
                 if ex.get("exercise_template_id") in AXIAL}
        for lift in sorted(lifts):
            out.append({"date": day, "lift": lift})
    out.sort(key=lambda s: (s["date"], s["lift"]))
    return out


def _plain(cell: str) -> str:
    """Normalize a Markdown table cell before matching on its value."""
    return (cell or "").replace("*", "").replace("_", "").strip().lower()


def load_injections(path: Path = INJECTIONS_MD) -> list[dict]:
    """The injection series from brain/injections.md.

    Deliberately NOT read from current-block.json: the series started 2026-07-03 and
    spans B4 and B5, so a block-scoped list drops every prior shot the moment a new
    block starts. Checks taken inside those dropped windows would silently re-bucket as
    "clean" and poison the comparison this module exists to produce.

    `cancelled` rows are kept in the file for the record but never mask a check.
    """
    if not path.exists():
        return []
    out = []
    for line in path.read_text().splitlines():
        m = INJ_RE.match(line.strip())
        if not m:
            continue
        status = _plain(m.group("status"))
        if status not in {"given", "expected", "cancelled"} or status == "cancelled":
            continue
        try:
            date_cls.fromisoformat(m.group("date"))
        except ValueError:
            print(f"⚠️ injections: skipping row with an impossible date {m.group('date')!r}")
            continue
        out.append({
            "date": m.group("date"),
            "status": status,
            "site": _plain(m.group("site")),
            "agent": _plain(m.group("agent")),
        })
    out.sort(key=lambda i: i["date"])
    return out


def _is_back_site(site: str) -> bool:
    """Does this injection go into the muscles a back check reports on?"""
    return any(w in (site or "").lower() for w in BACK_SITE_WORDS)


def _in_flare(check_dt: date_cls, injections: list[dict]) -> dict | None:
    """Is this check inside the ~72 h post-injection local-soreness window? If so it
    reports the shot, not the back — that distinction is the whole point of the split.

    Two filters, both load-bearing:
    - **`given` only.** An `expected` row is a prediction, and the dates in the record are
      explicitly approximate ("~Fri 2026-08-28"). Masking a real check with a shot that
      may not have happened would file a genuinely clean-week `sore` as "just the shot" —
      hiding the exact signal this comparison exists to surface.
    - **Back sites only.** A shoulder injection does not make the lower back sore.
    """
    for inj in injections:
        if inj.get("status") != "given" or not _is_back_site(inj.get("site", "")):
            continue
        try:
            given = date_cls.fromisoformat(inj["date"])
        except (KeyError, ValueError):
            continue
        if 0 <= (check_dt - given).days <= FLARE_HOURS // 24:
            return inj
    return None


def compliance(start: str, end: str, checks: list[Check] | None = None) -> dict:
    """Join every axial session in the window to its check. This is the gate:
    a session with no check is a session that cannot license progression."""
    checks = load_checks() if checks is None else checks
    by_date = {c.session_date: c for c in checks}
    injections = load_injections()

    rows = []
    for s in axial_sessions(start, end):
        c = by_date.get(s["date"])
        flare = _in_flare(date_cls.fromisoformat(s["date"]) + timedelta(days=1), injections) if c else None
        silent = c is None and s["date"] >= BY_EXCEPTION_FROM
        rows.append({
            "session_date": s["date"],
            "lift": s["lift"],
            "status": c.status if c else ("fine" if silent else None),
            "note": c.note if c else "",
            # A silent session under `back-check-by-exception` counts as reported fine.
            "logged": c is not None or silent,
            "silent": silent,
            "post_injection": bool(flare),
        })
    # A day that trained both lifts needs one check, not two.
    seen, deduped = set(), []
    for r in rows:
        if r["session_date"] in seen:
            continue
        seen.add(r["session_date"])
        deduped.append(r)

    logged = [r for r in deduped if r["logged"]]
    return {
        "window": {"start": start, "end": end},
        "sessions": deduped,
        "expected": len(deduped),
        "logged": len(logged),
        "missing": [r["session_date"] for r in deduped if not r["logged"]],
        "all_in": bool(deduped) and not any(not r["logged"] for r in deduped),
        "statuses": [r["status"] for r in logged],
    }


# `sore-step-down` [FB 2026-12-05]: consecutive `sore` reports on axial sessions -> what happens.
SORE_STEPS = {
    1: ("skip-top", "Next session of that lift: no top set, back-off sets only."),
    2: ("backoff", "Squat AND sumo at back-off loads only, until a session without a sore report."),
    3: ("stop", "Heavy squat and deadlift stop. Call the clinic."),
}
STOP_AT = 3


def escalation(checks: list[Check] | None = None,
               sessions: list[dict] | None = None,
               today: str | None = None) -> dict:
    """`sore-step-down` [FB 2026-12-05]: the current run of `sore` reports steps axial load down.
    1 sore -> skip the top set; 2 in a row -> back-off loads only; **3 in a row -> heavy axial
    stops** and he calls the clinic. Replaces the 2026-08-07 "two sore = stop", which was written
    as a condition of training against the doctor's advice mid-injection-series; that's over.
    Hard-stop *symptoms* (leg symptoms, night/rest pain, pain not settling in 24 h) are separate
    and still stop at once; they aren't counted here.

    'In a row' means consecutive **axial sessions**, not consecutive rows in the file. Anything
    between two sore reports that isn't sore breaks the run: a `fine`/`tight`, a silent session
    (silence = fine since `back-check-by-exception`), or an unlogged one before that.
    """
    checks = load_checks() if checks is None else checks
    if sessions is None:
        # Bounded by the caller's review date, not wall-clock today: regenerating a past
        # week (a documented workflow) must not see sessions that happened after it.
        sessions = axial_sessions("0001-01-01", today or date_cls.today().isoformat())

    # The timeline is every axial session, plus any check whose session predates the
    # synced log (added by hand with an explicit --lift) so it still counts.
    by_date = {c.session_date: c for c in checks}
    timeline = sorted({s["date"] for s in sessions} | set(by_date))
    # Silence = fine from BY_EXCEPTION_FROM (`back-check-by-exception`); before it, unknown.
    statuses = [by_date[d].status if d in by_date else ("fine" if d >= BY_EXCEPTION_FROM else None)
                for d in timeline]

    # The run that counts is the one reaching the most recent REPORTED session, with
    # nothing but sore in it. A later silent session (= fine) ends it.
    reported = [i for i, st in enumerate(statuses) if st is not None]
    last = reported[-1] if reported else None
    streak: list[int] = []
    if last is not None and all(st is None for st in statuses[last + 1:]):
        i = last
        while i >= 0 and statuses[i] == "sore":
            streak.insert(0, i)
            i -= 1
    n = min(len(streak), STOP_AT)
    step, action = SORE_STEPS.get(n, ("none", ""))

    # History: did any run ever reach the stop?
    ever, run = False, 0
    for st in statuses:
        run = run + 1 if st == "sore" else 0
        ever = ever or run >= STOP_AT
    return {
        "streak": len(streak),
        "step": step,
        "action": action,
        "tripped": len(streak) >= STOP_AT,
        "ever_tripped": ever,
        "dates": [timeline[i] for i in streak],
    }


def injection_comparison(checks: list[Check] | None = None) -> dict:
    """Off-week checks vs injection-week checks — the athlete's own question.

    If the injection weeks read consistently worse, his suspicion that the shots are
    driving it has evidence and the clinic needs to hear it. If both read the same,
    it is ordinary post-injection soreness, not the back getting worse.
    """
    checks = load_checks() if checks is None else checks
    injections = load_injections()
    if not injections:
        return {"available": False, "reason": "no injections recorded in brain/injections.md"}

    score = {"fine": 0, "tight": 1, "sore": 2}
    buckets: dict[str, list[Check]] = {"post_injection": [], "clean": []}
    for c in checks:
        key = "post_injection" if _in_flare(date_cls.fromisoformat(c.check_date), injections) else "clean"
        buckets[key].append(c)

    def summarize(group: list[Check]) -> dict:
        if not group:
            return {"n": 0, "mean": None, "counts": {s: 0 for s in STATUSES}}
        return {
            "n": len(group),
            "mean": round(sum(score[c.status] for c in group) / len(group), 2),
            "counts": {s: sum(1 for c in group if c.status == s) for s in STATUSES},
        }

    post, clean = summarize(buckets["post_injection"]), summarize(buckets["clean"])
    verdict = "not enough data"
    if post["n"] >= MIN_GROUP and clean["n"] >= MIN_GROUP:
        delta = post["mean"] - clean["mean"]
        if delta >= 0.5:
            verdict = "injection weeks read worse — tell the clinic"
        elif delta <= -0.5:
            verdict = "injection weeks read better — the treatment is helping"
        else:
            verdict = "no meaningful difference — reads as ordinary post-injection soreness"
    return {
        "available": True,
        "post_injection": post,
        "clean": clean,
        "verdict": verdict,
        "flare_hours": FLARE_HOURS,
    }


def summary(start: str, end: str, today: str | None = None) -> dict:
    """The blob the weekly review consumes. Compliance is scoped to the window;
    escalation and the injection comparison read the whole history up to `today` on
    purpose. `today` defaults to the window end so a past-dated report stays reproducible."""
    checks = load_checks()
    as_of = today or end
    return {
        "compliance": compliance(start, end, checks),
        "escalation": escalation(checks, today=as_of),
        "injection_comparison": injection_comparison(checks),
        "total_logged": len(checks),
    }


def render(summary_blob: dict) -> str:
    comp = summary_blob["compliance"]
    esc = summary_blob["escalation"]
    inj = summary_blob["injection_comparison"]
    lines = [
        f"### Next-day back checks — {comp['window']['start']} → {comp['window']['end']}",
        "",
        f"**{comp['logged']}/{comp['expected']} axial sessions checked.**"
        if comp["expected"] else "No squat or sumo sessions logged in this window.",
        "",
    ]
    for r in comp["sessions"]:
        if r.get("silent"):
            lines.append(f"- 🟢 **{r['session_date']}** ({r['lift']}) — nothing reported (by exception = fine)")
        elif r["logged"]:
            mark = {"fine": "🟢", "tight": "🟡", "sore": "🔴"}[r["status"]]
            flare = " *(inside the 72 h post-injection window)*" if r["post_injection"] else ""
            note = f" — {r['note']}" if r["note"] else ""
            lines.append(f"- {mark} **{r['session_date']}** ({r['lift']}) — {r['status']}{note}{flare}")
        else:
            lines.append(f"- ⬜ **{r['session_date']}** ({r['lift']}) — **no check logged**")
    if comp["missing"]:
        lines += ["", f"⚠️ **{len(comp['missing'])} missing.** No check, no progression."]
    if esc["streak"]:
        mark = "🚨" if esc["tripped"] else "🟡"
        lines += ["", f"{mark} **{esc['streak']} 'sore' in a row** ({', '.join(esc['dates'])}) — "
                      f"{esc['action']}"]
    lines.append("")
    if not inj.get("available"):
        lines.append(f"_Injection comparison unavailable: {inj.get('reason')}._")
        return "\n".join(lines)

    p, c = inj["post_injection"], inj["clean"]
    if p["n"] < MIN_GROUP or c["n"] < MIN_GROUP:
        need = max(MIN_GROUP - p["n"], 0), max(MIN_GROUP - c["n"], 0)
        lines.append(
            "**Injection weeks vs clean weeks** — not callable yet: "
            f"{p['n']} post-injection, {c['n']} clean. "
            f"Needs {need[0]} more post-injection and {need[1]} more clean check(s). "
            "This is the comparison that answers whether the shots are making it worse."
        )
    else:
        lines.append(
            "**Injection weeks vs clean weeks** (0=fine, 1=tight, 2=sore): "
            f"post-injection {p['mean']} (n={p['n']}) · clean {c['mean']} (n={c['n']}) "
            f"— {inj['verdict']}"
        )
    return "\n".join(lines)


def _current_block_window(today: date_cls) -> tuple[str, str]:
    block = json.loads(BLOCK_JSON.read_text())
    start = date_cls.fromisoformat(block["start_date"])
    return start.isoformat(), today.isoformat()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd")

    add = sub.add_parser("add", help="Append a back check")
    add.add_argument("session_date", help="Date of the squat/sumo session (YYYY-MM-DD)")
    add.add_argument("status", choices=STATUSES)
    add.add_argument("--lift", default="", choices=["", "squat", "sumo", "both"],
                     help="Inferred from the log when omitted")
    add.add_argument("--note", default="")

    ap.add_argument("--start")
    ap.add_argument("--end")
    ap.add_argument("--date", help="Override 'today'")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.cmd == "add":
        c = append_check(args.session_date, args.status, args.lift, args.note)
        print(f"Logged: {c.session_date} ({c.lift}) — {c.status}"
              f"{' — ' + c.note if c.note else ''}  [checked {c.check_date}]")
        return

    today = date_cls.fromisoformat(args.date) if args.date else date_cls.today()
    start, end = (args.start, args.end) if args.start and args.end else _current_block_window(today)
    blob = summary(start, end, today.isoformat())
    print(json.dumps(blob, indent=2) if args.json else render(blob))


if __name__ == "__main__":
    main()
