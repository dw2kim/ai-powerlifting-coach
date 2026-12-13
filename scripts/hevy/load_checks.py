"""Pre-push checks on the loads a block puts in front of the athlete in the app.

Two rules, both from his feedback on 2026-12-05:

- **`plate-loadable`**: every primary or secondary load has to be something he can put on
  the bar or the belt. A barbell is a 45 lb bar plus pairs of 45/25/10/5/2.5 plates, so
  barbell loads move in **5 lb**. A dip/pull-up belt takes single plates, so added load moves
  in **2.5 lb**. A 137.5 squat or a BW+67 dip is a number nobody can load.
- **`top-set-at-the-lid`**: where a lift is written as a range (`display_load` "405 -> 425"),
  the app's top set is the **lid**, not the floor. He trains off the app number, so a floor
  in the app became the target. The floor lives in the notes as the bad-day fallback.

`push_block` runs `check_spec` before it touches the API and refuses on any problem.

    python -m scripts.hevy.load_checks --spec brain/next-block-draft.json
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from scripts.hevy.rest_times import tier_for
from scripts.hevy.units import kg_to_lb
from scripts.hevy.warmups import _BW_LB, lift_kind

REPO_ROOT = Path(__file__).resolve().parents[2]
CHECKED_TIERS = ("primary", "secondary")
BAR_LB = 45
BARBELL_STEP_LB = 5.0      # 2.5 lb a side
BELT_STEP_LB = 2.5         # one 2.5 plate on the belt

_NUM = re.compile(r"\d+(?:\.\d+)?")


def _lb(kg: float) -> float:
    return round(kg_to_lb(kg), 2)


def _on_step(lb: float, step: float) -> bool:
    return abs(lb / step - round(lb / step)) < 1e-6


def lid_of(display_load: str | None) -> float | None:
    """The lid of a range written "floor -> lid" (or "floor → lid"), else None."""
    if not display_load:
        return None
    parts = re.split(r"->|→", str(display_load))
    if len(parts) < 2:
        return None
    nums = _NUM.findall(parts[-1])
    return float(nums[0]) if nums else None


def check_exercise(ex: dict, where: str) -> list[str]:
    if tier_for(ex) not in CHECKED_TIERS:
        return []
    kind = lift_kind(ex.get("name", ""))
    problems: list[str] = []
    sets = ex.get("sets", [])
    if kind in ("squat", "deadlift", "bench"):
        for s in sets:
            if s.get("weight_kg") is None:
                continue
            lb = _lb(s["weight_kg"])
            if lb < BAR_LB or not _on_step(lb - BAR_LB, BARBELL_STEP_LB):
                problems.append(f"{where} {ex['name']}: {lb:g} lb can't be loaded on a bar "
                                f"(45 bar + pairs of 45/25/10/5/2.5 → 5 lb steps)")
    elif kind in ("pullup", "dip"):
        for s in sets:
            if s.get("weight_kg") is None:
                continue
            lb = _lb(s["weight_kg"])
            if abs(lb - _BW_LB) < 0.01:
                continue  # bodyweight, logged as 1 lb (warm-up or a bodyweight working set)
            if not _on_step(lb, BELT_STEP_LB):
                problems.append(f"{where} {ex['name']}: BW+{lb:g} can't be loaded on a belt "
                                f"(2.5 lb steps)")
    lid = lid_of(ex.get("display_load"))
    working = [s for s in sets if s.get("type") != "warmup" and s.get("weight_kg") is not None]
    if lid is not None and working:
        top = _lb(working[0]["weight_kg"])
        if abs(top - lid) > 0.01:
            problems.append(f"{where} {ex['name']}: top set {top:g} isn't the lid {lid:g} "
                            f"(top-set-at-the-lid: the app shows the lid, the notes the floor)")
    return problems


def check_spec(spec: dict) -> list[str]:
    problems: list[str] = []
    for p in spec.get("prescriptions", []):
        where = f"W{p['week']}-{p['day']}"
        for ex in p.get("exercises", []):
            problems += check_exercise(ex, where)
    return problems


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spec", type=Path, default=REPO_ROOT / "brain" / "current-block.json")
    args = ap.parse_args()
    problems = check_spec(json.loads(args.spec.read_text()))
    for line in problems:
        print(f"✗ {line}")
    if problems:
        raise SystemExit(1)
    print("✓ every primary/secondary load is loadable, and ranged top sets sit at the lid")


if __name__ == "__main__":
    main()
