"""Accessory rotation check (`accessory-rotation`): did this block actually rotate anything?

B7 went out with 12 of its 14 accessories carried over from B6 and **zero** real rotations, and
nothing noticed until the athlete did. This makes the floor mechanical:

    python -m scripts.review.rotation_check                      # current block vs the one before
    python -m scripts.review.rotation_check --block brain/next-block-draft.json
    python -m scripts.review.rotation_check --week 3             # read the block at W3 (mid-block swaps)

**What counts as a rotation.** An accessory in the new block that wasn't in the prior block, paired
one-to-one with an accessory the prior block had and the new one dropped, **for the same muscle**
(Hevy's `primary_muscle_group` on the exercise template). Same target, new implement or angle.
- Same day is preferred when pairing, but any day is accepted.
- A new movement with no dropped partner for its muscle is an **addition** (the 1–2 "expansion"
  movements, or a re-entry). It doesn't count.
- A dropped movement with no new partner is a **drop**. It doesn't count either.

**The floor** (athlete, 2026-11-11): at least 4 rotations, and at least one on every training day.
Exit code 1 if it isn't met, so the design skill and a fresh push both stop on it.

**Tightened 2026-12-05** (athlete: *"I trusted you, but you didn't capture it"*):
- **Cosmetic swaps don't count.** Strip implement and handle words from both names (`movement_key`);
  if the movement left is the same, it's the same exercise on different equipment (pushdown bar →
  rope, lateral raise DB → cable, pec deck → cable reverse fly). Reported, not counted. A change of
  body position or line of pull (seated → lying leg curl, fly → crossover) is a real rotation.
- **Core rotates half** (`core-rotation`): at least 2 core movements not in the prior block.
- **Try a new** (`accessory-rotation`): at least one new accessory or core movement for a
  **neglected muscle**, a Hevy primary group with under 20 working sets in the log in the 180 days
  before the block starts (`neglected_muscles`).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from scripts.hevy.exercise_map import Resolver

REPO_ROOT = Path(__file__).resolve().parents[2]
CURRENT = REPO_ROOT / "brain" / "current-block.json"
ARCHIVE = REPO_ROOT / "data" / "block-archive"

SESSIONS = REPO_ROOT / "data" / "logs" / "sessions"

MIN_ROTATIONS = 4
MIN_PER_DAY = 1
MIN_CORE_ROTATIONS = 2
NEGLECT_DAYS = 180
NEGLECT_SETS = 20
_NOT_A_MUSCLE = {"cardio", "full_body", "other", "unknown"}

# Implement / handle words: changing only these is the same movement on other equipment.
_IMPLEMENT = {"cable", "machine", "dumbbell", "barbell", "smith", "rope", "v", "grip", "bar",
              "ez", "plate", "loaded", "kettlebell", "band", "single", "arm", "one", "two", "the"}
_SYNONYMS = [  # applied in order, on the lower-cased name
    (r"\btricep\b", "triceps"),
    (r"\bpressdown\b", "pushdown"),
    (r"\b(rear delt )?reverse (pec deck|fly|flye)\b", "reverse fly"),
    (r"\brear delt reverse fly\b", "reverse fly"),
    (r"\b(chest )?(fly|flye|butterfly|pec deck)\b", "fly"),
]


def movement_key(name: str) -> str:
    """The movement left once implement and handle words are gone: 'Triceps Rope Pushdown' and
    'Tricep Pushdown' are both 'triceps pushdown'. Position words (seated, lying, incline, chest
    supported) stay, because they change the angle."""
    n = name.lower()
    for pat, rep in _SYNONYMS:
        n = re.sub(pat, rep, n)
    words = re.findall(r"[a-z]+", n)
    return " ".join(w for w in words if w not in _IMPLEMENT)


def is_cosmetic(old: str, new: str) -> bool:
    return movement_key(old) == movement_key(new)


def neglected_muscles(start: str, resolver: Resolver, sessions: Path = SESSIONS,
                      days: int = NEGLECT_DAYS, max_sets: int = NEGLECT_SETS) -> dict[str, int]:
    """Hevy primary muscle groups with fewer than `max_sets` working sets in the `days` before
    `start` (YYYY-MM-DD), from the session archive. {muscle: sets}, least-trained first."""
    by_id = {t["id"]: t for t in resolver.templates}
    end = dt.date.fromisoformat(start)
    begin = end - dt.timedelta(days=days)
    sets: Counter = Counter({t["primary_muscle_group"]: 0 for t in resolver.templates})
    for f in sessions.glob("*.json"):
        s = json.loads(f.read_text())
        d = dt.date.fromisoformat(s["start_time"][:10])
        if not (begin <= d < end):
            continue
        for e in s.get("exercises", []):
            m = by_id.get(e.get("exercise_template_id"), {}).get("primary_muscle_group")
            if m:
                sets[m] += sum(1 for x in e.get("sets", []) if x.get("type") != "warmup")
    out = {m: n for m, n in sets.items() if n < max_sets and m not in _NOT_A_MUSCLE}
    return dict(sorted(out.items(), key=lambda kv: (kv[1], kv[0])))


@dataclass
class Lift:
    name: str
    day: str
    template_id: str
    muscle: str


@dataclass
class Report:
    block_id: str
    prior_id: str
    week: int
    prior_week: int | None
    rotations: list[tuple[Lift, Lift]] = field(default_factory=list)  # (out, in), real only
    cosmetic: list[tuple[Lift, Lift]] = field(default_factory=list)   # same movement, new equipment
    additions: list[Lift] = field(default_factory=list)
    drops: list[Lift] = field(default_factory=list)
    carried: list[Lift] = field(default_factory=list)
    days: list[str] = field(default_factory=list)
    core_new: list[Lift] = field(default_factory=list)
    core_prior: int = 0
    neglected: dict[str, int] | None = None   # None = not checked

    def incoming(self) -> list[Lift]:
        return [n for _, n in self.rotations] + [n for _, n in self.cosmetic] + self.additions

    def try_new(self) -> list[Lift]:
        """New accessory/core movements that hit a neglected muscle."""
        if not self.neglected:
            return []
        return [l for l in self.incoming() + self.core_new if l.muscle in self.neglected]

    def per_day(self) -> dict[str, int]:
        counts = {d: 0 for d in self.days}
        for _, new in self.rotations:
            counts[new.day] = counts.get(new.day, 0) + 1
        return counts

    def failures(self, min_total: int = MIN_ROTATIONS, min_per_day: int = MIN_PER_DAY) -> list[str]:
        out = []
        if len(self.rotations) < min_total:
            out.append(f"{len(self.rotations)} rotations, floor is {min_total}")
        empty = [d for d, n in self.per_day().items() if n < min_per_day]
        if empty:
            out.append(f"no rotation on {', '.join(empty)}")
        need_core = min(MIN_CORE_ROTATIONS, self.core_prior)
        if len(self.core_new) < need_core:
            out.append(f"{len(self.core_new)} core rotations, floor is {need_core} (`core-rotation`)")
        if self.neglected is not None and not self.try_new():
            out.append("no new movement for a neglected muscle (try-a-new)")
        return out


def accessories(block: dict, week: int | None, resolver: Resolver,
                tier: str = "accessory") -> list[Lift]:
    """Accessories in one week of a block, or (week=None) everything the block ever carried,
    each once, at the first day it appeared."""
    by_id = {t["id"]: t for t in resolver.templates}
    lifts: dict[str, Lift] = {}
    for p in sorted(block["prescriptions"], key=lambda p: p["week"]):
        if week is not None and p["week"] != week:
            continue
        if p.get("optional"):  # a travel session isn't part of the block's accessory slate
            continue
        for ex in p["exercises"]:
            if ex.get("tier") != tier:
                continue
            tid = resolver.resolve(ex["name"])
            muscle = by_id.get(tid, {}).get("primary_muscle_group") or "unknown"
            lifts.setdefault(f"{tid}/{p['day'] if week is not None else ''}",
                             Lift(ex["name"], p["day"], tid, muscle))
    return list(lifts.values())


def find_prior(block_id: str, current_path: Path = CURRENT, archive: Path = ARCHIVE) -> Path:
    """The block immediately before `block_id`: the newest archived (or current) block whose id
    sorts before it. The current block counts, because a draft for B8 is checked while B7 is
    still live and not archived yet."""
    candidates = {}
    for path in [*archive.glob("*.json"), current_path]:
        if not path.exists():
            continue
        bid = json.loads(path.read_text()).get("block_id", "")
        # A bridge (two sessions between blocks) isn't a block: compare against the real one.
        if bid and bid < block_id and "BRIDGE" not in bid.upper():
            candidates[bid] = path
    if not candidates:
        raise SystemExit(f"No block found before {block_id} to compare against.")
    return candidates[max(candidates)]


def compare(block: dict, prior: dict, resolver: Resolver, week: int = 1,
            prior_week: int | None = None, neglected: dict[str, int] | None = None) -> Report:
    new = accessories(block, week, resolver)
    # The prior block as a whole, unless a week is named: a lift it carried in any week was
    # "in the prior block", even if the last week (a deload, a cut) didn't have it.
    old = accessories(prior, prior_week, resolver)
    old_ids = {l.template_id for l in old}
    new_ids = {l.template_id for l in new}
    rep = Report(block["block_id"], prior["block_id"], week, prior_week,
                 # An optional day (a travel session he may skip) carries no rotation floor.
                 days=[d["label"] for d in block["days"] if not d.get("optional")])
    rep.carried = [l for l in new if l.template_id in old_ids]
    incoming = [l for l in new if l.template_id not in old_ids]
    dropped = [l for l in old if l.template_id not in new_ids]
    # Same-day pairs first, then any day: a chest fly swapped on D1 shouldn't be "used up" by
    # a chest movement added on D3.
    for same_day in (True, False):
        for inn in list(incoming):
            match = next((o for o in dropped if o.muscle == inn.muscle
                          and (o.day == inn.day or not same_day)), None)
            if match:
                (rep.cosmetic if is_cosmetic(match.name, inn.name) else rep.rotations).append((match, inn))
                incoming.remove(inn)
                dropped.remove(match)
    rep.additions = incoming
    rep.drops = dropped
    old_core = {l.template_id for l in accessories(prior, prior_week, resolver, "core")}
    rep.core_prior = len(old_core)
    rep.core_new = [l for l in accessories(block, week, resolver, "core") if l.template_id not in old_core]
    rep.neglected = neglected
    return rep


def render(rep: Report) -> str:
    prior = f"W{rep.prior_week}" if rep.prior_week else "(all weeks)"
    lines = [f"## Rotation check: {rep.block_id} W{rep.week} vs {rep.prior_id} {prior}", ""]
    lines.append("| Day | Out | In | Target |")
    lines.append("|---|---|---|---|")
    for old, new in sorted(rep.rotations, key=lambda r: r[1].day):
        lines.append(f"| {new.day} | {old.name} ({old.day}) | {new.name} | {new.muscle} |")
    if not rep.rotations:
        lines.append("| — | — | — | — |")
    lines.append("")
    per_day = rep.per_day()
    lines.append("**Per day:** " + " · ".join(f"{d} {n}" for d, n in per_day.items())
                 + f" · **total {len(rep.rotations)}**")
    if rep.additions:
        lines.append("**Additions (not rotations):** " + ", ".join(f"{l.name} ({l.day}, {l.muscle})" for l in rep.additions))
    if rep.drops:
        lines.append("**Drops (not rotations):** " + ", ".join(f"{l.name} ({l.day}, {l.muscle})" for l in rep.drops))
    if rep.cosmetic:
        lines.append("**Cosmetic swaps (same movement, new equipment, not counted):** "
                     + ", ".join(f"{o.name} → {n.name} ({n.day})" for o, n in rep.cosmetic))
    lines.append(f"**Carried over:** {len(rep.carried)}")
    lines.append(f"**Core rotations:** {len(rep.core_new)}"
                 + (" — " + ", ".join(f"{l.name} ({l.day})" for l in rep.core_new) if rep.core_new else ""))
    if rep.neglected is not None:
        lines.append(f"**Neglected muscles** (<{NEGLECT_SETS} working sets in the {NEGLECT_DAYS} days before the block): "
                     + ", ".join(f"{m} {n}" for m, n in rep.neglected.items()))
        hits = rep.try_new()
        lines.append("**Try a new:** " + (", ".join(f"{l.name} ({l.day}, {l.muscle})" for l in hits) if hits else "none"))
    fails = rep.failures()
    lines.append("")
    lines.append("❌ " + "; ".join(fails) + " (`accessory-rotation`)" if fails
                 else "✅ Floor met (`accessory-rotation`)")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--block", type=Path, default=CURRENT, help="Block JSON to check (default: current block)")
    ap.add_argument("--prior", type=Path, help="Block JSON to compare against (default: the one before)")
    ap.add_argument("--week", type=int, default=1, help="Week of the new block to read (default 1)")
    ap.add_argument("--prior-week", type=int, help="Week of the prior block to read (default: all of it)")
    args = ap.parse_args(argv)
    block = json.loads(args.block.read_text())
    prior_path = args.prior or find_prior(block["block_id"])
    prior = json.loads(prior_path.read_text())
    resolver = Resolver()
    neglected = neglected_muscles(block["start_date"], resolver) if block.get("start_date") else None
    rep = compare(block, prior, resolver, args.week, args.prior_week, neglected)
    print(render(rep))
    return 1 if rep.failures() else 0


if __name__ == "__main__":
    sys.exit(main())
