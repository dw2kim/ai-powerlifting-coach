"""End-of-W4 next-block draft — the deterministic bookends around the design skill.

The block-drafting *intelligence* runs as a scheduled Claude Code routine that invokes
the `designing-training-block` skill in draft mode (it writes
`brain/next-block-draft.{md,json}`). This module owns the two deterministic halves the
routine leans on:

  check   — Is the draft due? W4 Friday once W4's last session is logged; W4 Saturday regardless
            (`draft-before-the-weekend`: he reviews over the weekend, so it lands by Sat 8 pm).
            Optionally syncs the Hevy log so the draft is built on fresh actuals.
            Exit 0 = proceed, 3 = skip. The routine branches on the exit code.

  notify  — After the routine has written the draft files: render them to a Google Sheet
            (scripts.sheets.export_block), push a Telegram heads-up with the Sheet URL,
            and commit the draft to a `draft/next-block` branch (never master).

Routine flow:
  1. python -m scripts.review.draft_next_block check     # stop if it exits 3
  2. python -m scripts.hevy.sync_archive                 # (or `check --sync`)
  3. <run designing-training-block, draft mode>          # Claude writes the draft files
  4. python -m scripts.review.draft_next_block notify

Flags mirror weekly_review.py: --force (bypass guard), --date (override today),
--skip-sync, --no-commit, --dry-run.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import date as date_cls, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from ..hevy.block_report import REPO_ROOT, load_window
from ..notifications import telegram
from ..sheets.export_block import KG_TO_LBS, export
from . import handover
from .weekly_metrics import DAY_WEEKDAY, MAKEUP_TITLE_PREFIX, geometry

TZ = ZoneInfo("America/Toronto")
DRAFT_JSON = REPO_ROOT / "brain" / "next-block-draft.json"
DRAFT_MD = REPO_ROOT / "brain" / "next-block-draft.md"
CURRENT_BLOCK = REPO_ROOT / "brain" / "current-block.json"
DRAFT_BRANCH = "draft/next-block"

FRIDAY, SATURDAY = 4, 5  # date.weekday(): Mon=0 … Sun=6
_WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
SKIP_EXIT = 3

# Primaries to surface in the Telegram glance, with the JSON prescription name.
GLANCE_LIFTS = ["Low-bar Squat", "Comp Bench", "Sumo Deadlift", "Weighted Pull-up", "Weighted Dip"]


def _today(date_arg: str | None) -> date_cls:
    if date_arg:
        return date_cls.fromisoformat(date_arg)
    return datetime.now(TZ).date()


def _target_week(block: dict) -> int:
    """The week we draft at the end of: the penultimate week (before the deload).
    For a standard 5-week block that's W4."""
    return max(1, block.get("weeks", 5) - 1)


def last_session(block: dict, week: int) -> tuple[str, date_cls]:
    """(label, date) of a week's last prescribed session. Optional days (travel F1/F2) don't
    count, and a prescription's own `weekday` wins over the split's (B8 W3 trains D4 on Wed)."""
    start = date_cls.fromisoformat(block["start_date"])
    monday = start + timedelta(days=(week - 1) * 7)
    best: tuple[str, int] | None = None
    for p in block.get("prescriptions", []):
        if p.get("week") != week or p.get("optional") or p.get("day") not in DAY_WEEKDAY:
            continue
        wd = p.get("weekday")
        offset = _WEEKDAYS.index(wd) if wd in _WEEKDAYS else DAY_WEEKDAY[p["day"]]
        if best is None or offset > best[1]:
            best = (p["day"], offset)
    label, offset = best or ("D4", DAY_WEEKDAY["D4"])
    return label, monday + timedelta(days=offset)


def last_session_logged(block: dict, week: int, today: date_cls) -> bool:
    """Is the week's last session in the repo's Hevy archive? A workout started from that
    routine (title "W4-D4 …") counts on any day; otherwise any gym session on or after its
    scheduled date. Weekend make-ups don't count."""
    label, due = last_session(block, week)
    monday = due - timedelta(days=due.weekday())
    for w in load_window(monday.isoformat(), today.isoformat()):
        title = w.get("title") or ""
        if title.startswith(MAKEUP_TITLE_PREFIX):
            continue
        if title.startswith(f"W{week}-{label}") or (w.get("start_time") or "")[:10] >= due.isoformat():
            return True
    return False


def review_present(block_id: str | None) -> bool:
    """Is the running block's review on disk (`reviews/<block-id>.md`, provisional or final)?"""
    return bool(block_id) and (handover.REVIEWS / f"{block_id}.md").exists()


def evaluate_guard(today: date_cls, force: bool, kind: str = "draft") -> tuple[bool, dict]:
    """(proceed, geometry). `draft-before-the-weekend` [FB 2026-12-04]: the athlete reviews the
    draft over the weekend, so it lands before it. The job fires Fri and Sat ~8 pm Toronto:

      - **W4 Friday** (the penultimate week's): proceed once that week's last session is logged.
        If D4 slipped, wait.
      - **W4 Saturday**: proceed regardless. That is the deadline. (Sunday too, if it's run.)
      - **Later Fri/Sat/Sun** while the draft is missing or stale: catch up.
      - **Never over a current draft** (Saturday after a Friday draft is a clean no-op).

    Why catch-up exists at all: the original guard required `geo["week_no"] == target`, and
    `weekly_metrics.geometry` **clamps** week_no to the block length, so one missed firing became
    permanent silence (B7's start Monday arrived with no draft). Catch-up is conditioned on the
    draft, not on the date, so it can't churn out a second draft over one under review.

    `kind="review"` is the same calendar for the **noon review** (`review-before-the-draft`,
    FB 2026-12-05): it fires Fri and Sat ~noon Toronto and is "done" once `reviews/<block-id>.md`
    exists, instead of once a current draft does. A current draft also counts as done, because a
    draft never lands without its review (`review-with-draft`).
    """
    block = json.loads(CURRENT_BLOCK.read_text())
    geo = geometry(block, today)
    target = _target_week(block)
    weekday = today.weekday()
    # Unclamped, so it keeps counting past the end of the block (geometry() does not).
    start = date_cls.fromisoformat(block["start_date"])
    true_week = (today - start).days // 7 + 1
    draft_state, draft_id = handover.draft_status(block.get("block_id"))
    drafted = draft_state == "current"
    reviewed = review_present(block.get("block_id"))
    done = drafted or reviewed if kind == "review" else drafted
    in_target = true_week == target
    label, due = last_session(block, target)
    logged = in_target and weekday == FRIDAY and last_session_logged(block, target, today)
    on_time = not done and in_target and (logged or weekday >= SATURDAY)
    catching_up = not done and true_week > target and weekday >= FRIDAY
    waiting = not done and in_target and weekday == FRIDAY and not logged
    proceed = force or on_time or catching_up
    if on_time:
        reason = ("on time: W%d Friday, %s logged" % (target, label) if weekday == FRIDAY
                  else "deadline: W%d %s" % (target, _WEEKDAYS[weekday]))
    elif catching_up:
        reason = ("catch-up: past W%d and the review is missing" % target if kind == "review"
                  else "catch-up: past W%d and the draft is %s" % (target, draft_state))
    elif waiting:
        reason = ("waiting: W%d-%s (%s) isn't logged yet; Saturday is the deadline"
                  % (target, label, due.isoformat()))
    elif force:
        reason = "forced"
    elif done and true_week >= target:
        reason = ("already reviewed (%s)" % block.get("block_id") if kind == "review" and reviewed
                  else "already drafted (%s)" % draft_id)
    else:
        reason = "not due"
    geo.update({
        "target_week": target,
        "weekday": _WEEKDAYS[weekday],
        "true_week_no": true_week,
        "last_session": f"W{target}-{label} {due.isoformat()}",
        "draft_status": draft_state,
        "draft_block_id": draft_id,
        "review_present": reviewed,
        "guard_for": kind,
        "reason": reason,
    })
    return proceed, geo


def _top_set(block: dict, week: int, name: str) -> dict | None:
    """First WORKING set of a lift in a given week, for the Telegram glance.

    Skips warm-ups. Since `primary-warmup-ramp` (2026-10-02) every primary opens with a 135x8
    ramp, so `sets[0]` read "135x8" for every lift. Same bug `weekly_metrics._planned_top` had."""
    for presc in block.get("prescriptions", []):
        if presc.get("week") != week:
            continue
        for ex in presc.get("exercises", []):
            if ex.get("name") != name:
                continue
            working = [s for s in ex.get("sets", []) if s.get("type") != "warmup"]
            if working:
                return working[0]
    return None


def _glance(block: dict) -> str:
    """A compact W1→peak top-set summary of the drafted primaries."""
    weeks = block.get("weeks", 5)
    peak = max(1, weeks - 1)
    lines = []
    for name in GLANCE_LIFTS:
        w1, wp = _top_set(block, 1, name), _top_set(block, peak, name)
        if not w1 or not wp:
            continue
        is_bw = "pull-up" in name.lower() or "dip" in name.lower()

        def fmt(s):
            lb = round((s.get("weight_kg") or 0) * KG_TO_LBS)
            tag = f"BW+{lb}" if is_bw else f"{lb}"
            return f"{tag}×{s.get('reps')}@{s.get('rpe'):g}" if s.get("rpe") is not None else f"{tag}×{s.get('reps')}"

        lines.append(f"• {name}: W1 {fmt(w1)} → W{peak} {fmt(wp)}")
    return "\n".join(lines)


def _review_line() -> str:
    """Point at the running block's W1–W4 review, written in the same run (`review-with-draft`)."""
    try:
        bid = json.loads(CURRENT_BLOCK.read_text()).get("block_id")
    except (OSError, json.JSONDecodeError):
        return ""
    path = handover.REVIEWS / f"{bid}.md"
    return f"📝 {bid} review (W1–W4): reviews/{bid}.md\n\n" if bid and path.exists() else ""


def sync_log(skip: bool) -> bool:
    if skip:
        print("Skipping Hevy sync.")
        return True
    try:
        subprocess.run([sys.executable, "-m", "scripts.hevy.sync_archive"],
                       cwd=REPO_ROOT, check=True)
        return True
    except Exception as exc:  # noqa: BLE001 — resilience: draft off last-known data
        print(f"⚠️ Hevy sync failed ({exc}); proceeding on last-known data.")
        return False


def commit_draft() -> None:
    """Commit the draft files to a dedicated branch (never master), best-effort."""
    git = ["git", "-C", str(REPO_ROOT)]
    rels = [str(p.relative_to(REPO_ROOT)) for p in (DRAFT_MD, DRAFT_JSON) if p.exists()]
    if not rels:
        print("No draft files to commit.")
        return
    try:
        # Create or switch to the draft branch from current HEAD.
        exists = subprocess.run(git + ["rev-parse", "--verify", DRAFT_BRANCH],
                                capture_output=True).returncode == 0
        subprocess.run(git + ["checkout", DRAFT_BRANCH] if exists
                       else git + ["checkout", "-b", DRAFT_BRANCH], check=True)
        subprocess.run(git + ["add", "--", *rels], check=True)
        status = subprocess.run(git + ["status", "--porcelain", "--", *rels],
                                capture_output=True, text=True, check=True)
        if not status.stdout.strip():
            print("No changes to commit.")
            return
        block = json.loads(DRAFT_JSON.read_text())
        subprocess.run(git + ["commit", "-m",
                              f"draft: next block after {block.get('block_id','?')} (end-of-W4)"],
                       check=True)
        subprocess.run(git + ["push", "-u", "origin", DRAFT_BRANCH], check=True)
        print(f"Committed draft to {DRAFT_BRANCH}.")
    except Exception as exc:  # noqa: BLE001 — notification already shipped; don't hard-fail
        print(f"⚠️ Draft commit/push failed ({exc}). Draft files are on disk.")


def cmd_check(args) -> int:
    today = _today(args.date)
    proceed, geo = evaluate_guard(today, args.force, args.kind)
    print(json.dumps({"today": today.isoformat(), "proceed": proceed, **geo}, indent=2))
    if proceed and not args.no_sync:
        sync_log(args.skip_sync)
    return 0 if proceed else SKIP_EXIT


def cmd_notify(args) -> int:
    if not DRAFT_JSON.is_file():
        raise SystemExit(f"No draft at {DRAFT_JSON} — run the design skill (draft mode) first.")
    block = json.loads(DRAFT_JSON.read_text())
    title = f"{block.get('block_id', 'next-block')} DRAFT"

    if args.dry_run:
        url = "<dry-run: no Sheet>"
        export(block, title, dry_run=True)
    else:
        url = export(block, title) or "<no url>"

    msg = (
        f"📋 <b>Next-block draft ready</b> — {block.get('block_id','?')}\n"
        f"Drafted end of W4 from W1–W4 actuals. <i>Provisional</i> — review during the W5 "
        f"deload, finalize after the block review.\n\n"
        f"{_glance(block)}\n\n"
        f"{_review_line()}"
        f"Sheet: {url}"
    )
    if args.dry_run:
        print("\n===== TELEGRAM =====\n" + msg)
        return 0

    telegram.send_message(msg)
    print("Sent Telegram heads-up.")
    if not args.no_commit:
        commit_draft()
    return 0


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("check", help="Guard: is the draft due? W4 Fri (D4 logged) / W4 Sat (exit 3 = skip)")
    c.add_argument("--force", action="store_true")
    c.add_argument("--for", dest="kind", choices=("draft", "review"), default="draft",
                   help="draft (evening, done once a current draft exists) or review (noon, done "
                        "once reviews/<block-id>.md exists). Same W4 calendar.")
    c.add_argument("--date")
    c.add_argument("--no-sync", action="store_true", help="Don't sync even when proceeding.")
    c.add_argument("--skip-sync", action="store_true", help="Treat sync as a no-op success.")
    c.set_defaults(func=cmd_check)

    n = sub.add_parser("notify", help="Export Sheet + Telegram + commit the draft.")
    n.add_argument("--dry-run", action="store_true")
    n.add_argument("--no-commit", action="store_true")
    n.set_defaults(func=cmd_notify)

    args = ap.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
