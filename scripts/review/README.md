# Weekly training review → Telegram

Every **Saturday 11:00 a.m. US Eastern** a GitHub Action reviews the training week and
the block-to-date progress on the Big 5 (+ accessories) and pushes a punchy, emoji-rich
summary plus a progress chart to Telegram. The Hevy log is the source of truth.

## Pipeline (`weekly_review.py`)

1. **Time guard** — only proceeds at Sat 11:00 America/New_York (DST-safe; see schedule below).
2. **Sync** — `scripts.hevy.sync_archive` pulls the latest Hevy workouts so yesterday's
   session is present. Best-effort: a sync failure degrades to last-known data with a
   ⚠️ readiness caveat rather than skipping the review.
3. **Metrics** (`weekly_metrics.py`) — block/week geometry, data-readiness, this week's
   Big-5 top sets vs plan + RPE-cap flags, accessories, block-to-date e1RM, long-term trend.
4. **Load sync** (`scripts.sheets.reconcile_loads`) — diffs the plan's prescribed loads
   against the log and rewrites the **weeks still ahead** so the Sheet tracks what he
   actually trains, then re-renders the Sheet (rule `sheet-load-sync`). Metrics run first,
   so the week just finished is still judged against the plan it ran under. Best-effort:
   a failure here costs the sync, never the review. **Only accessories are auto-adjusted** —
   primaries and barbell secondaries are reported for a coaching decision, because their
   loads come from the intensity wave and the injury caps (`sumo-back-cap`, the squat axial
   cap), which deliberately sit *below* what the log shows.
5. **Chart** (`render_chart.py`) — two-panel PNG (this block by week + long-term by month).
6. **Narrative** (`narrate.py`) — Anthropic API (`claude-opus-4-8`) writes the coach-voice
   text from the stats + standing orders + notes. Falls back to a deterministic template
   if `ANTHROPIC_API_KEY` is unset or the call fails.
7. **Deliver** — `scripts.notifications.telegram` sends the chart (photo) + narrative.
8. **Archive** — snapshot to `reviews/weekly/<ISO-week>.md` (with the reconciliation
   summary appended), then commit the synced data + corrected block + snapshot (also keeps
   the scheduled workflow alive past GitHub's 60-day idle disable).

### Secrets

`HEVY_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `ANTHROPIC_API_KEY`, plus
`GOOGLE_SA_JSON` + `SHEETS_SPREADSHEET_ID` for the Sheet push. Without the Google pair the
review still ships and the block JSON is still corrected — only the Sheet write is skipped.

## Schedule (DST-safe)

GitHub cron is UTC with no DST, so the workflow runs at **both** `15:00` and `16:00` UTC on
Saturday and the in-script Eastern guard passes exactly one: 15:00 UTC = 11:00 EDT (summer),
16:00 UTC = 11:00 EST (winter). Manual runs: **Actions → Weekly training review → Run
workflow** (defaults to bypassing the guard).

## Local testing

```bash
# Preview message + chart, no Telegram, no commit, no network:
.venv/bin/python -m scripts.review.weekly_review --force --dry-run --skip-sync

# Just the numbers / the chart / the template message:
.venv/bin/python -m scripts.review.weekly_metrics --date 2026-06-20
.venv/bin/python -m scripts.review.render_chart  --date 2026-06-20 --out /tmp/chart.png
.venv/bin/python -m scripts.review.narrate       --date 2026-06-20 --fallback

# Load sync on its own — report is the default; nothing is written without --apply:
.venv/bin/python -m scripts.sheets.reconcile_loads
.venv/bin/python -m scripts.sheets.reconcile_loads --apply --push

# Real Telegram send (needs .env keys), but don't commit:
.venv/bin/python -m scripts.review.weekly_review --force --no-commit
```

## One-time setup

1. **Telegram bot** — talk to [@BotFather](https://t.me/BotFather) → `/newbot` →
   `TELEGRAM_BOT_TOKEN`. Send your new bot any message, then
   `curl https://api.telegram.org/bot<TOKEN>/getUpdates` and read `result[].message.chat.id`
   → `TELEGRAM_CHAT_ID`.
2. **GitHub secrets** — repo **Settings → Secrets and variables → Actions**, add:
   `HEVY_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `ANTHROPIC_API_KEY`.
3. **Local** (optional, for testing) — copy the same keys into `.env` (see `.env.example`).

> ⚠️ Security: `.env` with a live `HEVY_API_KEY` is currently tracked in git. Consider
> `git rm --cached .env`, rotating the key, and relying on the GitHub secrets above.

---

# Friday make-up → Hevy + Telegram

Every **Friday 12:00 p.m. US Eastern** (`weekend-makeup.yml`, rule `weekend-makeup`), the week's
missed accessories become **one home routine** in the Hevy folder **"Weekend Make-up"**,
overwritten each week. The list goes to Telegram, and a record goes to
`reviews/makeup/<ISO-week>.md`.

## Pipeline (`weekend_makeup.py`)

1. **Time guard**: the first Friday firing at or after 12:00 ET. The week's record file is the
   idempotency key. Same 16:00 + 17:00 UTC trick as the Saturday review.
2. **Sync** the Hevy log (best-effort).
3. **Plan vs log**: working sets prescribed vs logged per exercise, matched week-wide by the
   weekly review's own matcher (`weekly_metrics._match_all`), plus each swap's `also_counts`.
4. **Owed** = nothing logged, or 2+ sets short (1 short is ignored). Today's unlogged day (D4)
   is "not logged yet" and adds nothing. A past unlogged day was skipped, and its accessories
   are owed.
5. **Home swap** from `data/home-gym.json`: home exercise, load (`plan` / `log` median / `none`),
   class. Big-5 lifts and secondaries are never made up, and neither is anything marked `never`
   or missing from the table. At most 5 exercises, all @7, chest/triceps marked SAT ONLY.
6. **Push** to Hevy (PUT over last week's make-up, or create folder + routine), then Telegram,
   record, commit.

Make-up workouts keep their `Make-up …` title in the log, and `weekly_metrics._sessions_in`
leaves them out. That way a Saturday make-up never counts as the Friday→Saturday D4 slip, and a
home dumbbell load never anchors a gym prescription in the load sync.

```bash
# Preview this week's make-up: no Hevy write, no Telegram, no commit:
.venv/bin/python -m scripts.review.weekend_makeup --dry-run --date 2026-10-16

# Push it for real, but don't commit (needs HEVY_API_KEY; Telegram optional locally):
.venv/bin/python -m scripts.review.weekend_makeup --force --no-commit
```

Secrets: `HEVY_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.

---

# End-of-W4 next-block draft → Google Sheet

At the **end of Week 4** (the Sunday before the W5 deload) a scheduled Claude Code routine
drafts the *next* block and drops it into a Google Sheet, so it can be reviewed during the
deload and finalized before the new block starts. W5 is a deload — it produces no
design-relevant data, so W1–W4 actuals are the inputs and drafting at end-of-W4 is correct.
The draft is **provisional**: never auto-applied to `current-block.*`, never pushed to Hevy.

## ✅ Status (2026-12-04): wired, first firing Sun 2026-12-06

The 2026-11-01 note below found the root cause and fixed the guard, but **never built the
scheduler**. So B8's draft didn't happen on 2026-11-29 either, for the same reason B7's didn't:
nothing ran the routine. Replayed on 2026-12-04, the guard returns *proceed* on 11-29 (on-target)
and 12-06 (catch-up), so the guard was never the problem. Now wired:

| Half | Where | What |
|---|---|---|
| Draft | **Scheduled Claude Code cloud session**, `CRON_TZ=America/Toronto 47 19 * * 5,6` (Fri + Sat), fresh session per firing | Runs `draft_next_block.prompt.md`: guard (`--no-sync`; `sync-hevy-log` runs Fri + Sat at 17:30 EST / 18:30 EDT so D4 is in the repo) → **merge the noon review's branch** (or, only if none exists, write the W1–W4 review itself) → draft-mode design from it → commit, push, one draft PR with both (`review-with-draft`). W4 Fri drafts once W4's last session is logged; W4 Sat drafts regardless (`draft-before-the-weekend`, FB 2026-12-04). Every other firing stops at the guard. |
| Review (noon) | **Scheduled Claude Code cloud session**, `CRON_TZ=America/Toronto 42 11 * * 5,6`, fresh session per firing | Runs `review_block.prompt.md` (`review-before-the-draft`, FB 2026-12-05): `draft_next_block check --for review` (syncs Hevy itself) → W1–W4 provisional review opening with its `## Summary` (`review-summary`) → `Review: <id> W1–W4 (end-of-W4 review)` draft PR → dispatches `review-ready.yml` once, which sends the summary to Telegram. The evening draft merges that branch and designs from it. |
| Delivery | **GitHub Actions** `draft-next-block.yml`, on any push touching `brain/next-block-draft.json` | `draft_next_block notify --no-commit`: Sheet + Telegram. Has the secrets the session lacks. |

The scheduled task lives on the account, not in the repo. **If the prompt file changes, update
the task's prompt too.** `handover.py` stays as the safety net: if the Sunday session ever
fails, Saturday's review still goes red once the block has ended.

## History — status (2026-11-01): this had never actually run

Stated plainly because the docs below describe an intent, not a working system. On 2026-11-01 the
athlete asked why nothing had drafted B7 — which was due to start the next morning. Two defects:

1. **Nowhere runs it.** The note at the bottom says the job lives in "the local Claude app
   scheduler". No such scheduled task exists on the account, and `git log` on
   `brain/next-block-draft.{md,json}` shows **one** commit ever — a hand-written B04 draft from
   PR #17 in August. The file then sat on `2026-Q3-B04` until November, four blocks stale.
2. **The guard could only ever fire once.** `evaluate_guard` required `week_no == target`, and
   `weekly_metrics.geometry` **clamps** `week_no` to the block length — so from the W5 Sunday
   onward it can never match again. One missed firing was permanent silence. **Fixed**: a
   catch-up clause now proceeds on *any* Sunday past the target while the draft is missing or
   stale, and stops once a current draft exists.

**The safety net does not depend on any of this.** `handover.py` runs inside the **Saturday weekly
review** — a GitHub Actions job that has shipped every week for months. From the penultimate week it
reports whether the next block is drafted and whether the current block has a review, and **once the
block has ended with neither, the job fails red.** If the draft routine never runs again, the
handover check still catches it. Treat the pipeline below as the nice path and the handover check as
the one that's load-bearing.

## Why a routine, not a pure cron

The drafting itself is the `designing-training-block` skill (LLM work — retrospect,
theme, wave, accessories, log-grounded loads). So a **Claude Code routine** runs the skill;
`draft_next_block.py` owns only the deterministic bookends around it.

## Pipeline

The routine, fired **Friday and Saturday 19:47 America/Toronto**, runs (step 3 is split as above:
the session commits and pushes, Actions runs `notify`):

1. `python -m scripts.review.draft_next_block check` — **guard** (`draft-before-the-weekend`):
   the penultimate week's (W4's) **Friday once its last session is logged** (a routine title
   `W4-D4 …`, or any gym session on/after D4's date; make-ups don't count), its **Saturday
   regardless**, and any later Fri/Sat while the draft is missing or stale. Never over a current
   draft. Exit `0` = proceed (and sync the Hevy log), exit `3` = skip. Most firings are a no-op.
2. `designing-training-block` **in draft mode** (see the skill's "Draft mode" section): writes
   `brain/next-block-draft.{md,json}` with a PROVISIONAL banner; skips the review gate, the
   archive/overwrite, and the Hevy push. Obeys all binding rules — including
   `primary-backoff-volume` (squat/sumo backoff) and the `accessory-rotation` expansion
   clause (1–2 new movements).
3. `python -m scripts.review.draft_next_block notify` — render the draft to a Google Sheet
   (`scripts.sheets.export_block`, two colour-coded tabs: "&lt;Block N&gt; Overview" + "&lt;Block N&gt; Plan"), push a Telegram
   heads-up with the Sheet URL + a W1→peak glance, and commit the draft to the
   `draft/next-block` branch (never master).

**Finalization (after W5, athlete-driven):** run `reviewing-block` for the now-complete
block, reconcile its lessons + any Sheet edits against the draft, then promote it into
`brain/current-block.{md,json}`, archive the prior block, and push to Hevy.

## Local testing

```bash
# Guard only, across dates (exit 0 = proceed, 3 = skip); --no-sync avoids the Hevy API:
.venv/bin/python -m scripts.review.draft_next_block check --date 2026-06-28 --no-sync  # W4 Sun → proceed
.venv/bin/python -m scripts.review.draft_next_block check --date 2026-06-21 --no-sync  # W3 Sun → skip

# Sheet layout preview (no Google calls, no creds) — diff against the live B3 sheet:
.venv/bin/python -m scripts.sheets.export_block brain/current-block.json --dry-run

# Notify preview (needs a brain/next-block-draft.json present): prints Sheet grid + Telegram text
.venv/bin/python -m scripts.review.draft_next_block notify --dry-run
```

## One-time setup (Google Sheets)

The Sheet is created by a Google **service account** (so the routine needs no interactive login):

1. **GCP project** → enable the **Google Sheets API** and **Google Drive API**.
2. Create a **service account**, add a **JSON key**, download it → `GOOGLE_SA_JSON` path
   (keep the file outside the repo, e.g. `~/.gcp/`).
3. **Pre-make one spreadsheet** in your Drive (e.g. "Block Drafts") and **share it with the
   service account's email** (Editor). Its id (from `docs.google.com/spreadsheets/d/<ID>/edit`)
   is `SHEETS_SPREADSHEET_ID`. The SA rewrites its tabs each draft.
   > Why a pre-made sheet, not a folder: a service account has **no Drive storage quota**, so
   > it can't *create* files in a personal (`@gmail.com`) Drive — it can only edit a file
   > you've shared with it. (On Google **Workspace**, you can instead set
   > `SHEETS_DRIVE_FOLDER_ID` to a **Shared Drive** folder and get a new Sheet per block.)
4. Provision the env vars (`HEVY_API_KEY`, `TELEGRAM_*`, `GOOGLE_SA_JSON`,
   `SHEETS_SPREADSHEET_ID`) wherever the routine runs.

`gspread` + `google-auth` are declared in `pyproject.toml` — `pip install -e .` picks them up.

> **Where this runs (since 2026-12-04):** split across two places, because the half that needs
> Claude and the half that needs credentials live in different environments. The **draft** runs
> in a **scheduled Claude Code cloud session** (Sunday 12:39 Toronto). It has the repo but no
> Google, Telegram or Hevy keys. The **delivery** runs in **GitHub Actions**
> (`.github/workflows/draft-next-block.yml`), which has all three. The original intent, the local
> Claude app scheduler, was never set up. That's history now.
>
> In **GitHub Actions** a local path is meaningless on the runner. Store the **JSON content** (not a path) as a GitHub secret and pass it through:
> `env: GOOGLE_SA_JSON: ${{ secrets.GOOGLE_SA_JSON }}`. `export_block.py` detects a value
> starting with `{` and loads it as inline credentials — same var, both environments. Never
> commit the key file or a populated `.env`.
