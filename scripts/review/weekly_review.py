"""Weekly Saturday review — the entrypoint the GitHub Action runs.

Pipeline:
  1. Time guard — proceed on the first Saturday firing at/after 11:00
     America/New_York (DST-safe); later firings no-op on the week's snapshot.
  2. Sync the Hevy log so the data is fresh (best-effort; a sync failure degrades
     to last-known data with a readiness warning rather than skipping the review).
  3. Compute the weekly metrics.
  4. Reconcile the plan's loads against the log — correct the weeks still ahead and
     re-render the Sheet, so the plan tracks what he actually trains (`sheet-load-sync`).
  5. Render the PNG progress chart.
  6. Write the coach-voice narrative (Anthropic API; falls back to a template).
  7. Send the chart + narrative to Telegram.
  8. Archive a snapshot to reviews/weekly/ and commit the synced data + snapshot.

Flags:
  --force        bypass the time guard (manual / test runs)
  --dry-run      compute + render + print; no Telegram, no commit, no plan edits
  --no-commit    send, but don't commit/push (e.g. local Telegram test)
  --skip-sync    don't hit the Hevy API (offline testing)
  --no-reconcile      skip the load reconciliation entirely
  --reconcile-report  reconcile in report-only mode (no plan edits, no Sheet push)
  --date         review the week containing this date (YYYY-MM-DD)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import date as date_cls, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from ..hevy.block_report import DEFAULT_BW, REPO_ROOT
from ..notifications import telegram
from ..sheets import reconcile_loads as recon
from . import back_checks, handover
from .narrate import gather_context, narrate, render_fallback
from .render_chart import render
from .weekly_metrics import BLOCK_JSON, build_stats

EASTERN = ZoneInfo("America/New_York")
WEEKLY_DIR = REPO_ROOT / "reviews" / "weekly"
# Chart is a delivery artifact, not repo state — render to a temp path.
CHART_PATH = Path(tempfile.gettempdir()) / "weekly_review_chart.png"


def _eastern_now() -> datetime:
    return datetime.now(EASTERN)


def snapshot_path_for(day: date_cls) -> Path:
    """The week's snapshot file. Also the idempotency key for the time guard —
    one review per ISO week, whichever firing gets there first."""
    iso_year, iso_week, _ = day.isocalendar()
    return WEEKLY_DIR / f"{iso_year}-W{iso_week:02d}.md"


# The snapshot header, used to tell a Saturday review from an off-Saturday manual one.
_GENERATED_RE = re.compile(r"_Generated (\d{4}-\d{2}-\d{2})")


def week_already_reviewed(day: date_cls) -> bool:
    """Has this week's SATURDAY review shipped?

    The snapshot is keyed on the ISO week, and an off-Saturday manual run lands in the
    same ISO week as the Saturday that follows it — Monday 2026-08-31 and Saturday
    2026-09-05 are both 2026-W36. A Monday catch-up would otherwise consume the slot
    and make Saturday's scheduled run skip as "already shipped", losing the very
    review this branch exists to protect. So a snapshot only satisfies the week once
    it was generated on or after that week's Saturday.
    """
    path = snapshot_path_for(day)
    if not path.exists():
        return False
    found = _GENERATED_RE.search(path.read_text(encoding="utf-8"))
    if not found:
        return True          # pre-header snapshot: take it at face value
    saturday = day + timedelta(days=(5 - day.weekday()) % 7)
    return date_cls.fromisoformat(found.group(1)) >= saturday


LOOKBACK_WEEKS = 8
# Weeks that will never get a review — the block they belong to is archived, so a
# backfill would be wrong content (see _require_date_in_block). Listing one here is
# how a permanent gap stops re-firing the alarm every Saturday for eight weeks.
GAP_ACK = WEEKLY_DIR / ".gap-ack"


def _rel(path: Path) -> str:
    """Repo-relative path for display, never raising. A crash inside an error message
    would replace the message with a traceback about the message."""
    try:
        return str(path.relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def acknowledged_gaps() -> set[str]:
    if not GAP_ACK.exists():
        return set()
    return {line.split("#")[0].strip() for line in GAP_ACK.read_text().splitlines()
            if line.split("#")[0].strip()}


def missed_weeks(today: date_cls, lookback: int = LOOKBACK_WEEKS) -> list[str]:
    """Past Saturdays in the lookback window that never got a review.

    A run can only ever speak for itself, and a week is lost precisely when no run
    happens: if GitHub drops every firing there is nobody left to raise the alarm.
    So the alarm has to be raised afterwards, by the next review that does ship.

    This is the check that would have caught 2026-W30 on 2026-08-01 instead of five
    weeks later, and W35 on 2026-09-05 instead of by the athlete noticing his phone
    was quiet.

    Floored at the earliest snapshot on disk so it never flags the weeks before the
    review job existed.
    """
    existing = sorted(p.stem for p in WEEKLY_DIR.glob("*-W*.md"))
    if not existing:
        return []
    floor = existing[0]
    saturday = today - timedelta(days=(today.weekday() - 5) % 7)
    gaps = []
    for i in range(1, lookback + 1):   # from 1: the week being shipped is not a gap
        d = saturday - timedelta(weeks=i)
        iso_year, iso_week, _ = d.isocalendar()
        key = f"{iso_year}-W{iso_week:02d}"
        if key >= floor and not (WEEKLY_DIR / f"{key}.md").exists():
            gaps.append(key)
    return sorted(set(gaps) - acknowledged_gaps())


def _fail_on_gaps(gaps: list[str], handover_reasons: list[str] | None = None) -> None:
    """Report unfilled weeks / an overdue block handover and exit non-zero.

    Called by EVERY firing, shipping or skipping, so a later green skip cannot repaint the
    day. `handover_reasons` comes from `handover.blocking()` and is only ever non-empty once
    the block has actually ended — a draft that is merely due nags in the message instead.
    """
    handover_reasons = handover_reasons or []
    if not gaps and not handover_reasons:
        return
    if gaps:
        summary("", "### ❌ Weeks that never got a review", "",
                *[f"- `{g}`" for g in gaps], "",
                "Backfill one with `review_date` set to that Saturday — only if it falls "
                "inside the running block. Otherwise add it to "
                f"`{_rel(GAP_ACK)}` to acknowledge it.")
    if handover_reasons:
        summary("", "### ❌ Block handover overdue", "",
                *[f"- {r}" for r in handover_reasons], "",
                "Run the `reviewing-block` skill, then `designing-training-block`. "
                "The review is the documented gate on designing the next block.")
    raise SystemExit("; ".join(
        ([f"Weeks with no review: {', '.join(gaps)}"] if gaps else []) + handover_reasons))


def time_guard(force: bool) -> tuple[bool, str]:
    """(should we run, why).

    The job is scheduled several times on Saturday so that one firing lands at or after
    11:00 Eastern in either EDT or EST. This guard decides which firing does the work.

    It used to decide by matching the hour exactly (`now.hour == 11`), which assumed
    GitHub fires scheduled workflows on time. It does not — cron runs are best-effort and
    queue behind runner load, routinely by tens of minutes and occasionally by hours. Any
    firing that slipped past 11:59 Eastern missed the window, the job returned cleanly,
    and the review was dropped with a green check and no Telegram. That silently ate
    2026-W30 (both firings landed 12:02 and 13:06 ET) and 2026-W35 (14:10 and 15:20 ET),
    and 2026-W31 survived by 58 seconds.

    So the clock is no longer the thing that has to be exact. Run on any Saturday firing
    from 11:00 Eastern onward, and let the week's snapshot be the idempotency key — the
    later firings become the no-op instead of the delay becoming a dropped review. A
    delayed run still ships, just late. In EST the 15:00 UTC firing lands at 10:00 and is
    still correctly held back for the 16:00 one.

    The key is only as good as the tree it is read from. The concurrency group
    serialises firings but does NOT refresh a checkout, and a bare actions/checkout
    pins to the SHA that triggered the event — so a firing queued behind a delayed one
    would read a tree from before that run pushed, and re-send the review it is meant
    to skip. The workflow therefore checks out the branch tip by name, not the event
    SHA. If a push ever fails anyway this degrades to a duplicate review rather than a
    missing one — the right way round.

    **Sunday catches up (2026-12-13).** Same-day lateness was not the ceiling: W50's
    firings arrived at 00:48 and 01:18 ET *Sunday*, about 14 h late, and both skipped green
    as "not Saturday". A Sunday firing now ships the Saturday review if it never shipped,
    filed under that Saturday (`review_day`), so the week's key and the second firing's
    no-op both still work. Monday onward stays a skip; `missed_weeks()` raises it next week.
    """
    if force:
        print("Time guard bypassed (--force).")
        return True, "forced"
    now = _eastern_now()
    is_saturday = now.weekday() == 5
    late_sunday = now.weekday() == 6
    past_11 = now.hour >= 11 or late_sunday
    done = week_already_reviewed(review_day(now))
    ok = (is_saturday or late_sunday) and past_11 and not done
    reason = ("this firing does the work" if ok and is_saturday else
              "late firing (Sunday): ships Saturday's review" if ok else
              "not Saturday or Sunday" if not (is_saturday or late_sunday) else
              "before 11:00 ET" if not past_11 else
              "this week's Saturday review already shipped")
    print(f"Eastern now = {now:%Y-%m-%d %H:%M %Z} (Sat? {is_saturday}, Sun? {late_sunday}, "
          f"hour {now.hour}, already shipped? {done}) → {'proceed' if ok else 'skip'} — {reason}")
    return ok, reason


def run_date(now: datetime, force: bool) -> date_cls:
    """The date a run without --date reviews. Always Eastern, never the runner's clock:
    date.today() on GitHub is UTC, already Sunday for a Saturday firing after 19:00 ET. A
    scheduled firing that slipped into Sunday reviews Saturday (review_day); a forced
    run reviews the day it's run."""
    return now.date() if force else review_day(now)


def review_day(now: datetime) -> date_cls:
    """The Saturday a scheduled firing speaks for: today, or yesterday for a Sunday firing
    GitHub delayed past midnight."""
    day = now.date()
    return day - timedelta(days=1) if now.weekday() == 6 else day


def _require_date_in_block(day: date_cls) -> None:
    """Refuse a --date the running block does not cover.

    geometry() and current_week() both CLAMP to the current block, so backfilling a
    Saturday from an EARLIER block does not fail — it quietly reviews week 1 of the
    block running now, files it under the old week's name, and permanently silences
    the gap alarm for that week. Wrong content that also destroys the evidence of
    being wrong is worse than no content.
    """
    block = recon.load_block()
    start = date_cls.fromisoformat(block["start_date"])
    end = start + timedelta(days=block.get("weeks", 0) * 7 - 1)
    if not start <= day <= end:
        raise SystemExit(
            f"--date {day} is outside the running block {block.get('block_id')} "
            f"({start} → {end}). Reviewing it would clamp to a week of the CURRENT "
            f"block and file it under the wrong name. Add it to "
            f"{_rel(GAP_ACK)} instead."
        )


def summary(*lines: str) -> None:
    """Write the run's outcome to the Actions run page.

    In the runs list a green check that shipped a review and a green check that
    skipped one are the same pixel. That is how 2026-W30 sat unnoticed for five
    weeks and W35 for two days — the status was never wrong, it just never said
    what happened. This puts the outcome where it is read without opening a log.
    """
    print("\n".join(lines))
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
    except OSError as exc:  # noqa: BLE001 — a summary is never worth failing a send over
        print(f"⚠️ Could not write the job summary ({exc}).")


def sync_log(skip: bool) -> bool:
    """Pull the latest Hevy workouts. Best-effort: returns False on failure so the
    review still ships from local data with a readiness caveat."""
    if skip:
        print("Skipping Hevy sync (--skip-sync)")
        return True
    try:
        subprocess.run(
            [sys.executable, "-m", "scripts.hevy.sync_archive"],
            cwd=REPO_ROOT, check=True,
        )
        return True
    except Exception as exc:  # noqa: BLE001 — resilience is the point here
        print(f"⚠️ Hevy sync failed ({exc}); proceeding on last-known data.")
        return False


def reconcile_step(today: date_cls | None, bw: float, *,
                   enabled: bool = True, apply_changes: bool = True) -> dict | None:
    """Diff the plan's loads against the log; correct the weeks still ahead and push the
    Sheet (rule `sheet-load-sync`).

    Only accessories are rewritten, and only for weeks that haven't been trained — see
    `reconcile_loads` for why primaries are report-only. Entirely best-effort: this runs
    after the metrics are computed, so any failure here costs the load sync, never the
    weekly review itself.

    Returns the report (with `changes` / `pushed` attached) for the narrative, or None.
    """
    if not enabled:
        return None
    try:
        block = recon.load_block()
        report = recon.reconcile(block, today, bw=bw)
    except Exception as exc:  # noqa: BLE001
        print(f"⚠️ Load reconciliation failed ({exc}); plan left as-is.")
        return None

    # None (not []) in report-only mode, so the summary omits the "applied" section
    # instead of claiming nothing needed doing.
    changes: list[dict] | None = None
    pushed = False
    if apply_changes:
        changes = []
        try:
            changes = recon.apply_corrections(block, report)
            if changes:
                BLOCK_JSON.write_text(json.dumps(block, indent=2, ensure_ascii=False) + "\n")
                print(f"Load sync: rewrote {len(changes)} prescription(s) from W{report['from_week']}.")
        except Exception as exc:  # noqa: BLE001
            print(f"⚠️ Could not apply load corrections ({exc}).")
            changes = []
        if changes:
            # The Sheet is the athlete's surface — a corrected JSON nobody can see is
            # half a fix. Needs GOOGLE_SA_JSON + SHEETS_SPREADSHEET_ID; skipped without them.
            try:
                from ..sheets.export_block import export
                export(block, block.get("block_id", "block"), final=True)
                pushed = True
            except SystemExit as exc:      # missing creds — expected when unconfigured
                print(f"⚠️ Sheet not updated ({exc}). Corrections are in the block JSON.")
            except Exception as exc:  # noqa: BLE001
                print(f"⚠️ Sheet push failed ({exc}). Corrections are in the block JSON.")
    report["changes"] = changes
    report["pushed_to_sheet"] = pushed
    return report


def caption(stats: dict, synced: bool) -> str:
    geo = stats["geometry"]
    rd = stats["readiness"]
    flag = "✅" if rd["all_in"] else "⚠️"
    sync_note = "" if synced else " · ⚠️ sync failed"
    return (f"🏋️ {geo['block_id']} · Week {geo['week_no']}/{geo['weeks']} "
            f"{flag} {stats['generated_for']}{sync_note}")


def build_message(stats: dict) -> str:
    try:
        text = narrate(stats, gather_context())
        print("Narrative: Anthropic API")
        return text
    except Exception as exc:  # noqa: BLE001
        print(f"⚠️ Narrative API unavailable ({exc}); using template fallback.")
        return render_fallback(stats)


def write_snapshot(stats: dict, message: str) -> Path:
    WEEKLY_DIR.mkdir(parents=True, exist_ok=True)
    today = date_cls.fromisoformat(stats["generated_for"])
    path = snapshot_path_for(today)
    geo = stats["geometry"]
    header = (f"# Weekly review — {geo['block_id']} · Week {geo['week_no']}/{geo['weeks']}"
              f"\n\n_Generated {stats['generated_for']} (Saturday review). "
              f"Hevy log = source of truth._\n\n---\n\n")
    body = message + "\n"
    bc = stats.get("back_checks")
    if bc:
        # The compliance record is the audit trail behind "no check, no progression" —
        # keep it with the week it judged, not just in the file it was read from.
        body += ("\n---\n\n" + back_checks.render(bc) + "\n")
    report = stats.get("load_drift")
    if report:
        # Keep the audit trail of what the sync moved next to the review it moved on.
        body += ("\n---\n\n" + recon.render_md(report, report.get("changes")) + "\n")
    path.write_text(header + body)
    return path


def commit(paths: list[Path],
           message: str = "chore(review): weekly Saturday sync + snapshot") -> None:
    """Commit the synced data + snapshot so the repo stays fresh and the scheduled
    workflow stays alive (GitHub disables crons after 60 days of inactivity)."""
    rels = [str(p.relative_to(REPO_ROOT)) for p in paths]
    subprocess.run(["git", "-C", str(REPO_ROOT), "add", "--", *rels], check=True)
    status = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "status", "--porcelain", "--", *rels],
        capture_output=True, text=True, check=True,
    )
    if not status.stdout.strip():
        print("No changes to commit.")
        return
    subprocess.run(
        ["git", "-C", str(REPO_ROOT), "commit", "-m", message],
        check=True,
    )
    # Another job may have pushed to master since this checkout: the make-up, the log sync,
    # or the other half of a catch-up. 2026-12-13: the review's push lost that race to the
    # make-up after its Telegram had gone out, and the week's snapshot was dropped.
    for attempt in range(1, PUSH_ATTEMPTS + 1):
        if subprocess.run(["git", "-C", str(REPO_ROOT), "push"]).returncode == 0:
            print(f"Committed + pushed: {message}")
            return
        if attempt < PUSH_ATTEMPTS:
            print(f"Push rejected (attempt {attempt}); replaying this commit on the remote.")
            if not _replay_on_remote(message):
                print("Nothing of this job's left to push once the remote's sync was kept.")
                return
    raise SystemExit(f"Push failed after {PUSH_ATTEMPTS} attempts: {message}")


def _replay_on_remote(message: str) -> bool:
    """Put this job's commit back on top of the remote, keeping the REMOTE's Hevy sync.

    Every job commits its own sync of `data/logs`: a one-line cursor and CSVs rebuilt in
    full. Two syncs a few hours apart differ there whenever a workout landed between them,
    so a rebase conflicts on files nobody wrote by hand. The remote's sync wins: it is a
    whole, consistent snapshot, and the next sync carries it forward from its own cursor.
    Everything else of ours (the snapshot, the make-up record, a load sync in the block
    JSON) is merged three-way, and a real conflict there still fails loud.
    Returns False when nothing of ours is left to commit."""
    git = ["git", "-C", str(REPO_ROOT)]

    def out(*args: str) -> str:
        return subprocess.run([*git, *args], check=True, capture_output=True,
                              text=True).stdout.strip()

    ours = out("rev-parse", "HEAD")
    subprocess.run([*git, "fetch"], check=True)
    base = out("merge-base", ours, "@{u}")
    remote_synced = subprocess.run(
        [*git, "diff", "--quiet", base, "@{u}", "--", SHARED_SYNC]).returncode != 0
    keep = [f":(exclude){SHARED_SYNC}"] if remote_synced else []
    patch = subprocess.run([*git, "diff", "--binary", base, ours, "--", ".", *keep],
                           check=True, capture_output=True).stdout
    subprocess.run([*git, "reset", "--hard", "@{u}"], check=True)
    if patch.strip():
        applied = subprocess.run([*git, "apply", "--3way", "--index"], input=patch)
        if applied.returncode != 0:
            raise SystemExit(f"Push lost a race and this job's own files conflict with the "
                             f"remote's; resolve by hand. Commit {ours} has them: {message}")
    if subprocess.run([*git, "diff", "--cached", "--quiet"]).returncode == 0:
        return False
    subprocess.run([*git, "commit", "-m", message], check=True)
    return True


SHARED_SYNC = "data/logs"
PUSH_ATTEMPTS = 3


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-commit", action="store_true")
    ap.add_argument("--skip-sync", action="store_true")
    ap.add_argument("--no-reconcile", action="store_true",
                    help="Skip the plan-vs-log load reconciliation entirely")
    ap.add_argument("--reconcile-report", action="store_true",
                    help="Reconcile in report-only mode — no plan edits, no Sheet push")
    ap.add_argument("--date")
    ap.add_argument("--bw", type=float, default=DEFAULT_BW)
    args = ap.parse_args()

    backfill = False
    if args.date:
        _require_date_in_block(date_cls.fromisoformat(args.date))
        backfill = date_cls.fromisoformat(args.date) < _eastern_now().date()

    # An explicit --date IS the instruction to run; making it also depend on --force
    # means a dispatch that sets one and forgets the other skips green and does
    # nothing, which is the failure this whole branch exists to stop.
    proceed, why = time_guard(args.force or bool(args.date))
    if not proceed:
        # A skip is the correct outcome for every firing but the one that does the
        # work, so it stays green — turning the second firing red every Saturday
        # would train us to ignore a red Saturday, which is the actual failure mode
        # we are trying to fix. It must simply stop LOOKING like a shipped review.
        summary("### ⏭️ Weekly review skipped", "", f"**Reason:** {why}.", "",
                "No Telegram message was sent by this run.")
        # A skip must not repaint the day green. The firing that shipped may have
        # exited red over an unfilled gap; if the later firings returned 0 the
        # workflow's latest status — the thing actually glanced at — goes back to
        # green and hides it. So every firing reports the same gaps.
        _fail_on_gaps(missed_weeks(_eastern_now().date()))
        return

    if backfill:
        # reconcile derives from_week from the date it is given, so a backfill would
        # rewrite weeks already trained and push them to the live Sheet. A recovered
        # report never edits the plan.
        print(f"Backfilling {args.date}: load corrections are report-only.")

    synced = sync_log(args.skip_sync or args.dry_run)
    today = date_cls.fromisoformat(args.date) if args.date else None
    if today is None:
        today = run_date(_eastern_now(), args.force)
    # Metrics first: the week just finished is judged against the plan it actually ran
    # under, before the sync rewrites anything ahead of it.
    stats = build_stats(today, args.bw)
    # Block handover: does the next block exist, and did this one get reviewed? Computed
    # here because the Saturday review is the job that actually runs — the draft routine
    # lives in a local scheduler that never fired once (see handover.py's docstring).
    stats["handover"] = handover.state(
        json.loads(BLOCK_JSON.read_text()),
        date_cls.fromisoformat(stats["generated_for"]),
    )
    report = reconcile_step(
        today, args.bw,
        enabled=not args.no_reconcile,
        apply_changes=not (args.dry_run or args.reconcile_report or backfill),
    )
    if report:
        stats["load_drift"] = report

    render(stats, CHART_PATH)
    message = build_message(stats)
    cap = caption(stats, synced)

    # Surface lost weeks where he actually looks — his phone — not only in a job log.
    gaps = missed_weeks(date_cls.fromisoformat(stats["generated_for"]))
    if gaps:
        message += ("\n\n⚠️ <b>No review was ever sent for: "
                    + ", ".join(gaps) + "</b>")

    # The handover warning goes in the message, not only the job log: B7's start day
    # arrived with nothing and the only person who noticed was the athlete.
    ho_text = handover.render(stats["handover"])
    if ho_text:
        message += "\n\n" + ho_text

    if args.dry_run:
        print("\n===== CAPTION =====\n" + cap)
        print("\n===== MESSAGE =====\n" + message)
        if report:
            print("\n===== LOAD SYNC (report only in --dry-run) =====\n"
                  + recon.render_md(report, report.get("changes")))
        print(f"\n===== CHART =====\n{CHART_PATH}")
        summary("### 🔍 Dry run — nothing sent, nothing committed")
        return

    telegram.send_photo(CHART_PATH, caption=cap)
    telegram.send_message(message)
    print("Sent to Telegram.")

    snapshot = write_snapshot(stats, message)
    if not args.no_commit:
        commit([REPO_ROOT / "data" / "logs", REPO_ROOT / "brain" / "current-block.json", snapshot])

    geo = stats["geometry"]
    summary(f"### ✅ Weekly review shipped — {geo['block_id']} W{geo['week_no']}/{geo['weeks']}",
            "", f"- Telegram: **sent**",
            f"- Hevy sync: {'ok' if synced else '**failed** — ran on last-known data'}",
            f"- Snapshot: `{_rel(snapshot)}`")

    # Shipped first, complain second: a past gap must never withhold this week's
    # review, but it must not leave a green check either. Same for the handover — a block
    # that ended with no review and no next block is exactly the state nobody noticed.
    _fail_on_gaps(gaps, handover.blocking(stats["handover"]))


if __name__ == "__main__":
    main()
