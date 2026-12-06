# Routine prompt: end-of-W4 block review (noon)

> This is the prompt the scheduled Claude Code cloud session runs every **Friday and Saturday
> 11:42 America/Toronto** (a fresh session per firing). It was added on 2026-12-05 under rule
> `review-before-the-draft`. The athlete reads the review at lunch, before the draft lands
> that night. It is intentionally self-contained: the session starts cold. If you change this
> file, update the scheduled task's prompt to match. They are two copies of one thing.

You are the strength coach for this repository (read its CLAUDE.md). Today may be the Friday of
Week 4, after its last session. Review the running block (W1–W4) **now**, by itself, so the athlete
can read it before the evening draft. Most firings should do nothing.

1. **Guard.** From the repo root (if a dependency is missing, run `pip install -e .` and retry):
   ```
   python3 -m scripts.review.draft_next_block check --for review
   ```
   If it exits with **anything but 0**, **stop immediately**. Exit 3 means it isn't due: not W4,
   W4's last session isn't logged yet (Saturday will run it), or the review already exists. Do
   nothing else: no commit, no branch, no PR. Give one line with the guard's `reason`.
   On 0 it has also synced the Hevy log into `data/logs/`; this environment has the Hevy key.
   Use that data, but **don't commit `data/logs/`**. The `sync-hevy-log` Action commits it to
   master, and a second copy on this branch would conflict.

   Then check for one an earlier firing already opened (the guard reads master):
   ```
   gh api 'repos/dw2kim/ai-powerlifting-coach/pulls?state=open&per_page=100' --jq '.[].title'
   ```
   If any title ends with `(end-of-W4 review)` or `(end-of-W4)`, **stop**: the review exists.

2. **Review (W1–W4).** Invoke the `reviewing-block` skill in **provisional mode**. Write
   `reviews/<current block id>.md` with the PROVISIONAL REVIEW banner as its first line, **opening
   with the `## Summary`** (rule `review-summary`: 🔧 Improve · ✅ Did well · ➡️ Continue ·
   ❓ Questions for you · 📌 Worth mentioning · 🎯 Where this is going, short bullets, real numbers;
   🎯 ends on a "Coach:" line). Include the `## Coach's thinking` section and grade + re-project
   `brain/roadmap.md` (rule `coach-thinking`: he asked to learn the why, not just be audited). Update
   `reviews/README.md` and `data/maxes.md`. The plan comes from `brain/current-block.json`, the
   athlete's notes from the Hevy archive. Don't draft the next block: that's tonight's job, and it
   reads this review.

3. **Check.** `python3 -m scripts.review.review_notify --check` must pass. Fix the summary until it does.

4. **Deliver.** Commit only `reviews/<id>.md`, `reviews/README.md`, `data/maxes.md` and `brain/roadmap.md` on your
   session branch, push it, and open a **draft** PR titled
   `Review: <block id> W1–W4 (end-of-W4 review)`. The body gets the summary. Then send the Telegram,
   **once**, by dispatching the Action on your branch (it has the token, this session doesn't):
   ```
   gh api -X POST repos/dw2kim/ai-powerlifting-coach/actions/workflows/review-ready.yml/dispatches \
     -f ref=<your branch> -f 'inputs[pr_url]=<the PR url>'
   ```

End with the review's one-line verdict and the PR link. Tonight's 19:47 draft session merges this
branch into its own and builds on the review. It doesn't rewrite it, so merging the draft PR
merges both.
