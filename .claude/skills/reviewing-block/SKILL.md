---
name: reviewing-block
description: End-of-block retrospective. Soft review of a completed training block grounded in the Hevy log (source of truth) — what's been done, what to continue, what to improve, action items, plus power/health notes. Triggers at end of a block, on "review block N", or automatically when the next block is being designed and the prior block has no review.
---

# Reviewing a block (end-of-block retrospective)

## Where reviews live

`reviews/` at repo root. One file per block, `reviews/<block-id>.md`, indexed in
`reviews/README.md`. **One block must have exactly one review before the next block is
designed** — the `designing-training-block` skill checks for this and calls this skill if
the prior review is missing.

## Source of truth

**The Hevy training log is authoritative for what was lifted.** The Google Sheets are the
athlete's planning surface (planned loads, RPE targets, athlete notes) — useful for the
*plan* and the *subjective notes*, but never the source for actual numbers.

## Procedure

1. **Establish the block window.** Get start/end dates from `brain/current-block.md` (or the
   archived block file). If fuzzy, cluster Hevy session dates — blocks aren't tagged in the app.
2. **Pull the actuals** (source of truth):
   `python -m scripts.hevy.block_report --start <YYYY-MM-DD> --end <YYYY-MM-DD> --md`
   This emits, per Big-5 lift (+ key variants), the heaviest working set each session and the
   window's best e1RM, matched by the athlete's real template IDs. If a window seems to miss a
   lift, check whether it was logged under a new template id and add it to `LIFTS` in
   `scripts/hevy/block_report.py`.
3. **Pull the plan + subjective notes** from the block's Google Sheet (planned loads, RPE
   targets, athlete notes) and from `brain/memory.md` retrospectives.
3b. **Pull the accessory plan-vs-log diff**: `python -m scripts.sheets.reconcile_loads`
   (report-only). This is the accessory counterpart to step 2 — it sweeps every exercise and
   shows where the prescription was wrong all block. Feed the drifted ones into section 3 and
   the corrected anchors into the next block (`sheet-load-sync`). An **unmatched** name is a
   mapping bug to fix in `OVERRIDES`, not an untrained lift (`exercise-name-mapping`).
4. **Write the review** to `reviews/<block-id>.md`. It **opens with a summary** (rule `review-summary`),
   right after the header and the one-sentence verdict, then the sections below:
   - **Summary**: `## Summary`, five bold parts, in this order, each with 2–5 one-line bullets
     carrying real numbers. He reads it on the phone first, and often only this:
     - **🔧 Improve**: the honest part, compressed. Cap breaches by name.
     - **✅ Did well**: results *this block* (e1RM moves, caps held, attendance, his own fixes).
     - **➡️ Continue**: practices to *keep* into the next block. Not a repeat of "did well".
     - **❓ Questions for you**: what the log can't answer, aimed at a design decision ("was the
       fear the shoulder or missing the rep? shoulder → X, missing → Y"). Never filler.
     - **📌 Worth mentioning**: the rest: coach's own mistakes, health flags, a pattern to watch.
     - **🎯 Where this is going** (`coach-thinking`, FB 2026-12-06): the next block's key targets, the
       2–3 block projection against the 12-month goals (from `brain/roadmap.md`, re-projected after
       this block), and a **last bullet starting "Coach:"**: one line to him about his circumstances,
       his progress or his mistake. Earned by the numbers, never generic.
     `python -m scripts.review.review_notify --check` validates it, including the "Coach:" line and
     the `## Coach's thinking` section below.
   - **1. What's been done** — block summary + a Big-5 plan-vs-actual table with real e1RMs.
     Per `review-status-emoji`: show each Big-5 lift's **e1RM delta vs the prior block** (read
     the prior `reviews/<id>.md`) and a **status emoji** — 🟢 great · 🟡 okay/flat · 🔴 needs
     attention. Call out **bench** explicitly (priority lift).
   - **2. What to continue** — what's working; keep it.
   - **3. What to improve / change** — the honest part. Name RPE-cap breaches explicitly.
   - **4. Action items** — concrete, carried into the next block. Check off ones already addressed.
   - **Coach's notes — power & health** — one short paragraph each. Tie to the Big-5 weak points
     and to `brain/active-issues.md` (shoulder).
   - **`## Coach's thinking`** (`coach-thinking`, required by `review_notify --check`). This is where he
     learns, so teach rather than audit:
     - **Why it happened:** the mechanism behind this block's biggest move and its biggest miss. Example:
       *"bench moved because frequency changed, not effort. Same set two blocks running under one
       exposure, then +9 with two."*
     - **Grade the roadmap:** fill this block's rows in `brain/roadmap.md`'s graded table (projected,
       actual, hit, why), then re-project the next 2–3 blocks there. Strike through superseded
       projections; don't delete them. Show the updated projection table here.
     - **What I'd do as his coach next, and why**, in plain terms. This becomes the draft's brief.
     Breaches still get named in section 3, but they shouldn't be most of the review's words.
5. **Write the block's maxes back to `data/maxes.md`.** The review is the only place real
   e1RMs get computed, and `designing-training-block` anchors prescriptions off that file —
   if the review doesn't write them, nothing does. (It sat at "values as of Block 2 start"
   for three blocks, still claiming the dip was removed and comp bench untrained.)
   - Update each Big-5 lift whose block best **exceeds** the recorded max, from the step-2
     e1RMs. Bump the `Last updated:` line to `<YYYY-MM-DD> (<block-id>)` and delete prose
     notes the block has made false.
   - **Guard — skip any lift whose numbers were suppressed by an active cap.** B5's squat and
     sumo ran at ~48% under `masked-pain-load-cap`; writing those back would record a
     regression that never happened. A capped lift **keeps its prior max**, with a dated note
     saying which cap held it and until when. Check `brain/active-issues.md` before writing.
6. **Update the index** `reviews/README.md`: add the row with window + one-line verdict + link.
7. **Append a one-line pointer** to `brain/memory.md` if the review surfaced a durable pattern.
8. **Commit** with a coach-voice message.

## Tone

Soft but honest (per the active project instructions). It's a review to learn from, not a scolding — but if a cap was
blown or a deload was skipped, say so plainly. Always include the WHY.

## Provisional mode (end of W4, the noon review)

The **noon review** routine (`scripts/review/review_block.prompt.md`, Fri/Sat 11:42 Toronto,
`review-before-the-draft`) runs this skill by itself once W4's last session is logged. It opens a
`Review: <id> W1–W4 (end-of-W4 review)` PR and dispatches the `review-ready` Action, which sends the
Summary to Telegram. He reads it at lunch. The evening draft routine
(`draft_next_block.prompt.md`, 19:47) merges that branch and designs from the review; it only runs
this skill itself if no review exists by then (`review-with-draft`).
W5 is a deload: it produces no design-relevant data, so W1–W4 is the whole review that matters.

- **Window:** W1 Monday → today (W4's last session). Same procedure, steps 1–7.
- **Banner** as the first line of `reviews/<block-id>.md`, exactly:
  `> ⚠️ PROVISIONAL REVIEW — W1–W4 only, written end of W4 with the next-block draft. W5 addendum at finalization.`
  `scripts/review/handover.py` reads that phrase to report the review as written-but-provisional.
- **No Google credentials in the cloud session.** Plan from `brain/current-block.json`; the
  athlete's subjective notes from the Hevy exercise notes in `data/logs/sessions/`. Skip the
  Sheet. `reconcile_loads` runs offline.
- **Maxes (step 5):** write them. A deload week never sets a max.
- **Index (step 6):** add the row with "(W1–W4; W5 pending)" in the window column.
- Commit it in the same PR as the draft — it's the reason the draft says what it says.

**At finalization (after W5):** append a short `## W5 addendum` (deload executed as written or
crept, anything W5 changed), **delete the banner**, fix the index window. That's the whole job —
don't rewrite the W1–W4 review.

