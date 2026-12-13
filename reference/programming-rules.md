# Programming Rules

> **Active, enforced rules distilled from [`feedback/log.md`](../feedback/log.md).**
> The `designing-training-block` skill MUST read this before prescribing, and
> `reviewing-session` honors the RPE conventions. Each rule cites the feedback that
> spawned it. To change a rule, log new feedback (don't silently edit) — the log is the
> audit trail.

## Priorities

- **big5-priority** — Always drive the Big 5 (squat, bench, sumo deadlift, weighted pull-up,
  weighted dip) as the primary lifts. **Bench is the current weakest — bias block design toward
  bench progress** (frequency, volume, variant choice, and supporting accessories like triceps
  and upper-back) without neglecting the others. Re-check "weakest lift" each block from the
  Big-5 e1RM trend; update this rule when it changes. [FB 2026-06-18]
- **alternating-axial-emphasis** — **Blocks alternate which axial lift is heavy.** One block runs
  **heavy squat / moderate sumo**, the next **heavy sumo / moderate squat**. The moderate lift
  keeps its day and pattern but does not peak. This satisfies the project overlap rule by keeping
  only one axial lift heavy at a time. Every block states the current and prior axial emphasis;
  bench, pull-up, and dip keep their own waves. [FB 2026-08-29]
  **Reaffirmed as the standing structure 2026-11-08** — and **"moderate" does not mean easy.** The
  moderate lift is *somewhat challenging, at a level that's good for the lower back*: its band starts
  at **~85% of the top set the prior heavy block reached for that lift** (never a reset to B6's 255–315),
  climbs gently, RPE ≤7, no peak. **From B8 the heavy lift returns toward the pre-injury norm** —
  squat 455–485, sumo through `sumo-back-cap` — the B8 design brief. [FB 2026-11-08]

## Loads & progression

- **loads-from-logs** — Suggested loads come from actual Hevy working sets, not planning-sheet
  estimates or guesses. For any exercise, pull the recent working load with
  `python -m scripts.hevy.block_report --exercise "<name>" --recent <days>` and anchor the
  prescription on the **median working load**. This applies to accessories especially, but
  use the log for everything when it's available.
  **Implement-swap conversion:** when rotating an accessory to a different implement
  (dumbbell↔cable↔machine), don't guess — look up the original load in the log/workout CSV,
  then **web-research the equivalent load on the new implement** and prescribe from that.
  [FB 2026-06-14, extended 2026-06-18]
- **sheet-load-sync** — `loads-from-logs` binds at *design* time; this keeps it true *during*
  the block. **Every week (Saturday review), reconcile the plan's prescribed loads against the
  Hevy log and correct the weeks still ahead**, then re-render the Sheet — so the Sheet never
  drifts from what he actually lifts. Run
  `python -m scripts.sheets.reconcile_loads [--apply --push]` (report-only by default).
  - **Anchor** = median of the last 3 logged sessions' top working loads. Median, not max —
    it tracks the current level and shrugs off one stray entry.
  - **Only accessories are auto-adjusted.** Big-5 primaries and the barbell secondaries are
    *reported* and left to a coaching call: their loads come from the intensity wave and from
    injury caps (`sumo-back-cap`, the squat axial cap) that deliberately sit **below** the log.
    Auto-chasing the log there would silently undo a restriction.
  - **Only future weeks.** Weeks already trained are the record of what was prescribed.
  - **Shape is preserved** — one scale factor per exercise, so the wave and the W5 deload keep
    their relative depth. This re-bases a wrong anchor; it is not progression
    (`accessory-progression` still governs how loads climb).
  - **First exposures**: a movement programmed at a placeholder load (no history to anchor on)
    gets rebased flat onto the log as soon as there are real sessions — that's the fix for
    "went in at 1 lb, he does 90".
  - **🔒 `hold` overrides the sync.** Set `"hold": true` + `"hold_reason"` on a prescription entry
    and the sync reports it but never rewrites it. **Required whenever a load is deliberately
    below what the log says** — medical restriction, technique work, a deload the athlete keeps
    ignoring. The primaries/secondaries guard alone is *not* enough: an **accessory** can be
    deliberately under-prescribed too, and B5 caught this live — Weighted Back Extension was held
    at bodyweight because trigger-point injections went into those exact muscles, and the sync
    would have rebased it to 45 lb the following Saturday, silently undoing a medical restriction.
    A hold is only lifted by a human. [FB 2026-08-07]
- **secondary-first-exposure** — A secondary rotated in with **no recent log anchor** — never
  trained, or last trained more than ~6 months ago — is prescribed **conservatively from what he
  completes**, never converted from the primary's load. Athlete's own words: fine to run these
  "as long as we keep it conservative on the weight load".
  - **No anchor at all** (Front Squat: 3 sessions ever, 135 lb in 2023, 115×5 Dec 2025) — treat
    as a first exposure. Start light enough to own the position, build from the logged result.
  - **Stale anchor** (High-bar Squat: 345 median / 375 max top set, but last trained Dec 2025 and
    before the back went under treatment) — the number is history, not a starting point. Open
    well under it and let the log re-establish the level.
  - **Never** derive the load by converting from the current primary. High-bar is not low-bar
    minus a percentage, and a 405 lb low-bar does not authorize a 345 lb high-bar re-entry.
  This is the prescription-time counterpart to `sheet-load-sync`'s first-exposure rebasing:
  that one fixes a wrong anchor mid-block, this one avoids setting a wrong anchor at design
  time. [FB 2026-08-21]
- **axial-return-ladder** — Coming back to heavy squat/sumo after a medical restriction, the load
  climbs on a **gate, not a schedule**:
  - **Advance** to the next rung only when the previous session's **next-day back check reads
    "fine"** (`brain/back-checks.md`).
  - **"tight" → hold the rung**, repeat the same load next session. A hold is not a failure; it's
    the ladder working.
  - **"sore" → `sore-step-down`** (1: skip the top set · 2 in a row: back-off loads · 3 in a row: stop
    heavy axial, call the clinic). Replaced "twice = stop" on 2026-12-05.
  Set the destination from the Hevy log, but treat the **ramp rate** as the exposure. While
  injections continue, every rung remains an absolute load under `masked-pain-load-cap`, never an
  RPE target. [FB 2026-08-29]
  - **Squat: return closed 2026-10-18, at the athlete's call**, after 415×3 @7 in B6 W3 (~496 e1RM). The
    squat is a normal primary again: floor plus "work up to @8", with a lid set from his pre-injury log
    (455–465×3), not a gated rung. Back checks stay as the record; the hard stops above are still hard
    stops. **Sumo is still on the ladder** until B7 is designed. Not a clinical clearance: if the clinic
    restricts axial load, `clinical-override` puts the squat back on it. [FB 2026-10-18]
- **axial-floor-range-ceiling** — Once an axial lift is out of a medical course (injection or
  medication window) but still on `axial-return-ladder`, write each gated rung as a **floor → range →
  ceiling**, not a single number. The **floor** is the rung: gated by the ladder, the bad-day load in the
  notes, and the backoffs key off it. *(Since 2026-12-05 the app shows the **ceiling**, see `top-set-at-the-lid`.)* The **range** above it is earned on the day, only when the last morning
  check was *fine*, a clean unmedicated check is on file, last week's top was ≤@7.5 and the warm-ups move
  fast. Climb in 10s and stop at the week's RPE or the ceiling. The **ceiling** is hard: above it is creep
  and forfeits the next rung. Going above the floor inside the range is not creep. **Next week's floor
  never moves with what the range reached.** State the floor, range and ceiling in the Hevy notes and
  `display_load`. Inside a medical window the rung stays a single fixed load (`masked-pain-load-cap`).
  **Why:** the athlete peaks at 475–485 historically and a single 405 read as a cap on a good day, with a
  real worry about losing strength, groove and tempo. A range lets a good day count without letting a
  good day reset the ladder. [FB 2026-09-27]
- **accessory-progression** — Accessories progress *gradually*: hold a load for 2–3 weeks,
  then small bumps. Do **not** apply the primary/secondary "+5 lb each week" default to
  accessories. They should still trend up across blocks, just slowly. [FB 2026-06-14]
- **accessory-effort-cap** — **Effort goes to the Big 5.** Accessories run **at least 3 working sets,
  stopping at @8** (or the slot's own lower cap — shoulder slots stay @7). They are never the hardest
  sets of the day. The weekly review flags any accessory logged @9+ the same way it flags a primary.
  **Why:** in B6 W1–W2, primaries logged @6 while accessories logged @8.5–9.5 and sessions ran 80–120 min
  against a 60-min cap. Bench and pull-up have been flat for three years. **The @8 stop is the fix, not
  the set count.** 2 sets (10-12) was tried and reversed: he logged 3 on 30 of 32 accessory slots in
  W3–W5 anyway. **Never fewer exercises either.** He keeps every movement, and the per-day accessory
  count is his. [FB 2026-10-12, set floor FB 2026-10-29]
- **primary-backoff-volume** — Backoff volume matches the athlete's **actual logged
  working-set counts** (from the Hevy log: 139 squat / 163 sumo / 83 bench sessions), NOT a
  flat guess, and **tapers one set at the W4 peak** (which is what he already does when the
  top goes heavy). Backoff sets (excl. the top set), W1·W2·W3·W4·W5:
  - **Low-bar Squat (D1)**: **4·4·4·3·3** — his standing 5-working-set norm.
  - **Sumo Deadlift (D4)**: **3·3·3·2·3** — his recent 4-working-set norm; drops at the heavy-single peak.
  - **Comp Bench (D1, priority)**: **4·4·4·3·3** — one more than B3 (was 3); within his
    historical 5–8 working-set capacity, and bench is the priority push.
  **Top sets are unchanged** — backoff-only. Other lifts keep their existing scheme.
  [FB 2026-06-29, revised from volume analysis 2026-07-01]

## Accessory rotation & interference

- **accessory-rotation** — Rotate accessories *mindfully* across blocks: change **only a few**
  per block, never all of them — keep continuity while giving variant exposure over time (no
  doing the identical movement for years). A "rotation" = same target muscle, different
  implement (dumbbell → cable → machine), OR more specific targeting (e.g. general back →
  rear-delt-specific). **Primaries (Big 5) never rotate** — only accessories. When you rotate,
  apply the implement-conversion step of `loads-from-logs`.
  **Expansion/shock:** beyond carry-over, each block deliberately introduces **1–2 genuinely
  new** accessory/secondary movements that expand an under-trained muscle group for novel
  stimulus — while keeping ≥1 carry-over per slot and primaries fixed. State explicitly which
  1–2 movements were added and which group each expands. [FB 2026-06-18, extended 2026-06-29]
  **Floor: at least 4 accessory rotations per block, and at least one on every training day
  (D1–D4)** — so every session has something new in it. Same target, new implement or angle; on
  top of the 1–2 new movements. **A drop, a re-entry or an addition is not a rotation** — B7 had two
  drops, one re-entry, one new, and **zero rotations**; 12 of its 14 accessories were B6's, and 9 had
  run since B5. Medical limits narrow the options; they don't excuse zero. Every block prints a
  **rotation table** (day · out · in · target · why) with the count. **Checked by
  `scripts/review/rotation_check.py`**: a rotation = a dropped accessory paired with a new one for
  the same Hevy primary muscle group. A first push of a new block refuses under the floor
  (`--skip-rotation-check` / workflow input only on the athlete's say-so).
  [FB 2026-11-11, athlete set 4; check built 2026-11-11]
  **Tightened 2026-12-05: cosmetic swaps don't count.** A swap of implement or handle on the *same
  movement* is not a rotation: pushdown bar → rope, lateral raise DB → cable, pec deck → cable reverse
  fly. A rotation changes the **movement, body position or line of pull**: seated → lying leg curl
  (hip angle), machine fly → cable crossover, chest-supported row → seated cable row, pushdown →
  kickback. `rotation_check` strips implement and attachment words from both names; if what's left
  matches, the pair is reported as a cosmetic swap and not counted. B8's first draft passed the old
  check with 4 "rotations", two of them a handle change.
  **Try a new, every block (enforced 2026-12-05).** At least one new movement in the block must
  target a **neglected muscle**: a Hevy primary group with **under 20 working sets in the 180 days
  before the block starts**. `rotation_check` prints those groups from the log and refuses without
  one. Pick from the bottom of that list, inside the medical limits. The "1–2 genuinely new" line
  above was in this file since 2026-06-18, and B8's draft still shipped a re-entry in its place. A
  rule without a check doesn't hold. *"I want to target the muscles that I can't target in the previous
  blocks. Going forward, always something like 'try a new'."* [FB 2026-12-05]
- **core-rotation** — **Rotate 2 of the 4 core movements every block** (one per training day, so
  half). Keep the day's pattern (`core-every-day`: anti-lateral-flexion · anti-rotation ·
  anti-extension · spine-neutral endurance) and change the movement inside it. Rotate the ones
  that have run longest. A held core movement still **progresses** (time, load or reps from the
  log). Side Plank, Pallof, Dead Bug and Bird Dog ran unchanged and unprogressed from B5 to B8's
  first draft. **No ab wheel at his gym.** `rotation_check` refuses fewer than 2 core rotations.
  [FB 2026-12-05]
- **superset-same-equipment** — **A superset only pairs two exercises done on the same equipment**:
  dumbbell + dumbbell, cable + cable, barbell + barbell. **A machine never goes in a superset** —
  you can't hold the chest fly machine while you're on the leg curl, so machine + machine and
  machine + anything else are both out. When the session needs time back and nothing pairs, unpair
  rather than force it; a rotation onto a matching implement (machine fly → cable fly next to a
  cable pushdown) is the legitimate way to create a pair. **Enforced at push time**:
  `push_block.check_supersets` refuses a mismatched pair before anything reaches Hevy (Hevy files
  cable under "machine", so the check reads "(Cable)" in the title). [FB 2026-11-11]
- **axial-variant-weekly** — **Every block carries one barbell variant for the *moderate* axial lift,
  on its own day (D2 or D3)**: heavy-squat block → a **hinge** variant (paused sumo, paused RDL); heavy-sumo
  block → a **squat** variant (paused or tempo low-bar). It's the moderate lift's second exposure, chosen
  from the `secondary-rotation` pool. **Fixed load, @7 cap, ≤4 reps, never a peak.** Placement **(athlete's call, 2026-11-08)**: **heavy-squat block → hinge variant on D2** (pull-up first, pull-up
  held conservative); **heavy-sumo block → squat variant on D3**, the day before the heavy pull. The D3 cost is
  real (erectors and adductors the day before the heaviest sumo of the block) and the athlete accepts it for
  Mon/Thu squat spacing. **Guardrails on the D3 squat variant:** fixed load, **@6.5 cap**, ≤3×3, never above
  ~70% of the D1 squat; and **if any Saturday sumo check reads `tight`, the variant moves to D2 from the next
  week — no debate.** Straps optional (the elbows hurt on pulling, not gripping). Gated on the back check like
  any axial lift. **Barbell only** — it has to feel like a secondary, not an accessory
  (athlete). **B8's pick: Paused Sumo, pause just above the knee** (the hitch position). This
  reverses the B5 cut of the paused squat (it was removed for being a second axial session — that's now
  the point). [FB 2026-11-08]
- **secondary-rotation** — Rotate the **secondary** movement for the three barbell lifts
  (squat, bench, sumo deadlift) across blocks: **0–2 rotations per block, coach's discretion.**
  Hold a secondary when a weak point is better served by staying on it — don't rotate for its
  own sake. Distinct from `accessory-rotation` (accessories + the 1–2 new-movement expansion);
  this governs only the barbell-lift secondary slot. **Primaries never change; pull-up & dip
  secondaries are out of scope.**

  **The pools live in `data/movement-library.csv`, not in this rule.** Read them with
  `python -m scripts.sheets.export_movement_library --pools`, which prints each pool with a
  live verdict per movement (`Available now` · `In use — B<n>` · `Blocked — medical`). The
  athlete maintains the roles in the **Movement Library** tab of the Sheet; the pools follow
  from them. The old hard-coded list is gone — it had drifted from what he actually trains
  (it named a 3-1-0 Tempo *Squat* he has never logged, and omitted six variants he has).

  - **Secondary pools are complete.** A movement not listed as a `Secondary` for that lift is
    not a legal secondary. Don't invent one; add it to the library first.
  - **`Blocked — medical` is not selectable** while it holds. It's set per movement in the
    library for the loaded hinges, the repeat-axial squat variants and the erector-taxing rows,
    for as long as the low back is under treatment.
  - **Accessories in the library are a subset, not the pool.** It lists only barbell options —
    optional, good to have. Dumbbell, cable and machine accessories are chosen as before, under
    `accessory-rotation`; the library never claimed to cover them.

  When you rotate, apply the variant/implement load-conversion step of `loads-from-logs`. The
  Sheet colour-codes each lift's primary + secondary with one shared tint.
  [FB 2026-07-03, pools moved to the library 2026-08-21]
- **core-every-day** — **Every training day carries at least one core/abs accessory**, and each
  day gets a **different pattern** so they aren't redundant: anti-lateral-flexion (side plank) ·
  anti-rotation (Pallof press) · anti-extension (dead bug) · spine-neutral endurance (bird dog).
  While the low back is under treatment, prefer **anti-movement** work and avoid **loaded lumbar
  flexion** (cable crunch, sit-ups) and **hip-flexor-dominant** work (hanging leg raise — the
  psoas attaches onto L1–L5 and pulls on the treated segments). [FB 2026-08-07]
- **muscle-coverage-audit** — Before finalizing a block, **audit muscle coverage across all
  training days** and state the result: quads · hamstrings · glutes · erectors · chest · triceps ·
  front delts · lateral delts · rear delts · lats · mid-back · biceps · core. Name any group left
  uncovered **as a deliberate decision with a reason**, not by omission. The B5 audit caught three
  real holes (lateral delts, biceps, core-on-one-day-only) plus a day carrying two triceps
  movements while another day ran thin. **Balance days by working-set volume, not accessory
  count** — a day with two primary lifts needs fewer accessories than a day with one.
  [FB 2026-08-07]
- **whole-body-every-day** — **Every session hits the whole body: at least one lower-body, one
  upper push, one upper pull and one core movement, every day.** Emphasis is allowed and expected. A
  bench day can lean chest and a pull day can lean back; the rule is **coverage, not even
  distribution**. The off-emphasis regions get a *dose* (one accessory, 3 working sets — see `accessory-effort-cap`), not parity.
  This is the per-day check; `muscle-coverage-audit` stays the per-block check across the 13 groups.
  The dose **inherits every constraint of its day**: `accessory-day-interference` picks the
  movement (lowest cost to the next day, e.g. leg extension rather than leg press before sumo,
  and a chest-supported mid-back row rather than a lat-heavy pull before the pull-up), and medical
  caps still apply (no loaded hinge or axial squat pattern just to fill the lower slot). State the
  per-day table in the block file. **Why it exists:** the 2026-09-24 bridge Thursday had no lower
  body at all, and the athlete filled it himself with an off-plan 415×10 ×3 leg press, 24 h before
  the sumo read. A hole in the plan gets filled at 6am, by feel, at a load nobody chose.
  [FB 2026-09-24]
- **equipment-fallbacks** — **The gym is busy and the session is capped at 60 minutes. When a
  machine or implement is occupied he substitutes an equivalent movement rather than waiting, and
  that is correct behaviour — not non-compliance, not drift, not a mapping bug.** Athlete's own
  words: *"there are only a few machines, so if they're all allocated/full, then most of the time I
  go for the alternative movement... time to time only when the machine/tool are not available."*
  - **Reading the log:** a session showing a different movement in a known slot is an **equipment
    substitution until proven otherwise.** Do not flag it, do not "fix" the mapping, and do not
    read it as a rule breach. B5 had me call a compliant 3-session run (Rear Delt Reverse Fly
    Machine at 100/100/115 against a prescribed 110) a plan/log disagreement, off one fallback
    session at 28 lb.
  - **Anchoring:** `sheet-load-sync` anchors a slot on the **primary movement's** sessions only.
    **Never blend a fallback's load into the median** — a 110 lb machine fly and a 28 lb dumbbell
    fly in one slot produce a garbage anchor that drags the prescription down.
  - **Design-time obligation:** every **machine-dependent accessory** ships with a **named fallback
    and its own written load.** This is the `clinical-override` corollary applied to equipment — he
    follows a number on a page reliably and generates one badly in the moment, and a fallback picked
    at 6am under time pressure is exactly "in the moment". Ground the fallback's load in the log
    where he has history for it; where he doesn't, prescribe it conservatively
    (`secondary-first-exposure`).
  - **The fallback inherits every constraint of the slot it fills** — RPE caps, ROM rules, shoulder
    and back restrictions, `accessory-day-interference`. A forced implement change does not carry
    the cap away with it. B5, 2026-09-01: DB Shoulder Press (@7 cap, dumbbells prescribed
    *because* the shoulder has two partial-thickness tears and needs to choose its own path)
    became **Barbell OHP at @9.5**. The swap was likely forced; the @9.5 was not.
  - **Primaries and secondaries have no fallbacks.** A busy rack means wait, not substitute. This
    applies to accessories only.
  - **Some fallbacks are forbidden, and the plan must say so** — a substitution can quietly
    reintroduce exactly what a restriction removed. Standing examples while the back is under
    treatment: **no standing/barbell calf raise** for the seated one (axial compression), **no
    loaded hinge** for a leg curl, **no barbell OHP** for a DB press. Name the ban next to the
    fallback, not in a separate document. [FB 2026-09-05]
- **accessory-day-interference** — Accessories must not compromise the *next* training day.
  Schedule: D1 Mon · D2 Tue · D3 Thu · D4 Fri. D1→D2 and D3→D4 are back-to-back (no rest):
  **D1 accessories must not pre-fatigue D2** (esp. back work vs D2 pull-up), and **D3
  accessories must not pre-fatigue D4** (esp. lats/adductors vs D4 sumo). D2→D3 has Wednesday
  off, so **D2 accessories are unconstrained.** This extends CLAUDE.md's primary-lift overlap
  rules down to accessories. [FB 2026-06-18]

- **cap-is-a-target** — An RPE cap on a lift that is **not** injury-restricted is a ceiling to
  *approach*, not a number to stay under. B4 proved the failure mode: after three blocks of
  breaching caps, the athlete over-corrected and peaked comp bench at **@6 against an @8
  allowance** on a bench-led block. When a lift is in "strive" posture, write the peak as an
  **instruction plus a load range** — "work up to @8, 255–270×2, take the heaviest set that stays
  ≤@8" — never a single number at a cap RPE. Reserve fixed-load prescriptions for lifts under an
  injury cap, where the load *is* the restriction (`sumo-back-cap`, the squat axial cap).
  [FB 2026-08-07]
- **clinical-override** — **A doctor's training restriction outranks every rule in this file and
  every number in the block.** When one lands, rewrite the block to fit it rather than negotiating
  around it, and record the instruction verbatim in `active-issues.md` with its expiry. Two
  corollaries learned 2026-08-07:
  - **Clarify the scope before assuming a conflict.** "Stop heavy lifting" from a clinician who
    just heard about a 465 lb squat almost certainly means *the 465*, not a 185 lb technique squat.
    Athlete and doctor usually aren't disagreeing — they're using one word for two different
    things. Get the specific question asked before treating it as a dispute.
  - **Write the light numbers down.** This athlete follows a number on a page reliably and cannot
    reliably generate one in the moment (B4 W1 sumo: planned 345, pulled 425; squat backoffs @8.5
    under a cap written to stop that). "Train light" as a instruction is not a restriction.
  Volume rules yield too — `primary-backoff-volume` was deliberately broken for B5's squat/sumo.
  [FB 2026-08-07]
- **masked-pain-load-cap** — When an injection is active in a joint or region — **corticosteroid
  *or* local anesthetic ("freezing")** — the pain signal is **chemically muffled**, so pain-based
  and RPE-based guardrails stop protecting that structure. Cap the affected lifts **by absolute
  load** for the injection window and the weeks after, and lift the cap on **doctor clearance** —
  not on the series ending, not on a clean scan, and never on how it feels. **Anesthetic is the
  worse case, not the milder one**: it produces profound, immediate numbness for hours, where a
  steroid dulls pain gradually over days. Established for the lower back / squat + sumo; **applies
  to the shoulder and bench the moment a shoulder injection starts** (still not given as of
  2026-08-07 — the athlete must report it so bench and dip get the same treatment).
  **EXTENDED 2026-09-22 to systemic analgesia.** The mechanism is masked pain, not the needle: a
  prescribed **oral analgesic and/or muscle relaxant** masks the same signal **continuously for the
  whole course**, where an injection masks for hours. While such a course is active, the affected
  region's lifts are capped by absolute load exactly as under an injection, back checks logged
  inside the window are tagged **medicated** and are not comparable to unmedicated ones, and the cap
  lifts on the course finishing **plus** a clean unmedicated check — never on "doing great".
  **Muscle relaxants carry a second problem that has nothing to do with pain, and it is usually the
  stronger objection**: they lower muscle tone and motor-neuron excitability — the same quality the
  **brace** depends on — on top of drowsiness and reduced coordination under a loaded bar. Hold
  maximal axial attempts for the course regardless of what the back check says.
  **Read the dose before sizing the masking claim**: a low starting dose (e.g. pregabalin 25 mg BID,
  the bottom of a range that runs many times higher) masks modestly, and overstating it costs
  credibility the next time a real restriction is needed. Name the drug and the dose in
  `active-issues.md`, never just "painkillers".
  [Sep 11 visit, reported 2026-09-22; drugs confirmed 2026-09-23 — baclofen 10 mg BID +
  pregabalin 25 mg BID]
  **A clearance can be GRADED, and a graded clearance moves the cap rather than removing it**
  (added 2026-08-28 after *"start with a 25% weight increase and see how it goes"*). Convert it to
  one conservative **absolute-load step**, still not autoregulated while the region is masked.
  If the percentage base or repeat rate is unclear, record that uncertainty, use the current
  trained load as the conservative base, round down to a loadable number, and confirm it at the
  next visit. Never compound a one-step percentage.
  The cap is only fully removed by an unambiguous, unconditional clearance. [FB 2026-08-07,
  extended by the 2026-08-28 clinical update]

## RPE conventions

- **blank-rpe** — A blank RPE is read **with common sense, by context**, on every lift (primary,
  secondary and accessory alike). Hevy's ladder starts at @6, so a blank is often the only way to
  log an easy set, but it can also be a missed tap.
  - **Some sets of the exercise rated, later ones blank at the same load** → a missed tap. Read the
    blanks as the last logged RPE. A **leading** blank (set 1 blank, set 2 rated) reads as the next
    logged set.
  - **A blank backoff** (lighter than a rated top set) → **@5 or less**. He rates his backoffs, so a
    blank one was too easy to rate.
  - **No set of the exercise rated that session** → **@5 or less**. He'll usually raise the load next
    time and rate it then.
  - **Load raised and still blank** → still **@5**. The app has no number below 6 for him to enter.
  Never flag a blank as missing data or ask him to fill it in. Only a **logged** RPE is a cap signal,
  and **@9+ on an accessory** is the one worth reacting to. The weekly review implements this
  (`scripts/review/weekly_metrics.effective_rpes`: logged / carried `*` / floor `@≤5`).
  [FB 2026-06-14 as `accessory-rpe`; FB 2026-09-25 `blank-rpe-below-6`; replaced by this, FB 2026-09-27]
- **accessory-rpe** — *Superseded by `blank-rpe`.* (Was: a blank accessory = @7–8.)
- **rpe-hevy-ladder** — Every prescribed RPE must be a value the Hevy app can actually record:
  **{6, 7, 7.5, 8, 8.5, 9, 9.5, 10}**. There is **no 6.5, and nothing below 6** — never program
  @6.5 / @5.5 / @5. Round submax (backoff / calibration) targets **down** to the nearest ladder
  value to keep them easy; **deloads target @6** (the floor), with the deload driven by the
  **load drop**, not a sub-6 RPE. Binds `designing-training-block` output and any hand edit to a
  block JSON. [FB 2026-07-04]

## Data hygiene

- **log-rep-sanity** — The Hevy log is the source of truth, but raw reps can be mis-punched
  (a trailing-digit slip like **5 → 50**). Since e1RM is Epley-based, one phantom high-rep set
  would silently become the reported PR (195x50 → ~520 lb) and poison any window that touches it.
  **When pulling data, `block_report.py` validates reps and auto-corrects obvious slips:** a
  working set above `--rep-ceiling` reps (**default 20** — the whole log has exactly one legit
  >12-rep set, a 2023 squat rep-out) is repaired by inferring the intended reps from the
  **same-weight sibling sets** that session (195x50 next to three 195x5 → read as 195x5), and the
  fix is reported under `corrected`. A set is only **excluded + `flagged`** when there's no
  same-weight sibling to infer from — then don't trust the number; have the athlete fix it in Hevy.
  Correction is at read time (raw JSON stays a faithful Hevy mirror; self-heals if the app is
  fixed). Applies to every read of the log: block design, block/weekly/session reviews. When a
  review surfaces a `corrected` set, mention it so the athlete can clean the source. [FB 2026-07-13]
- **exercise-name-mapping** — A plan name that doesn't resolve to the Hevy template he *currently*
  logs under reads as "no history", and every log-grounded rule silently degrades to a guess —
  it's what let the Sheet sit 55 lb light on Reverse Pec Deck and label a 66-session Incline DB
  Press "NEW". When adding or renaming an exercise, resolve it against the log
  (`block_report.py --exercise "<name>"`) and add an `OVERRIDES` entry in
  `scripts/hevy/exercise_map.py` if it doesn't match. Templates get **abandoned** as well as
  renamed (he moved off "Triceps Pushdown" in Jan 2026) — point the override at the one with
  recent sessions. `reconcile_loads` flags unmatched names; treat that as a bug, not a data gap.
  [FB 2026-08-07]

## Hevy routines (what actually lands in the app)

> The app is what he trains off at 6am. If the Sheet and the app disagree, the app wins by
> default — so the push has to be exact, not approximately right.

- **hevy-load-fidelity** — **A pushed routine must show the same load the Google Sheet shows,
  to the pound.** Hevy stores kg and converts for display, so a load that isn't stored as an
  exact pound equivalent surfaces in the app as junk precision — a 70 lb pull-up read
  **"70.11 lb"**, which is not a number anyone can put on a bar.
  - Convert with **Hevy's own factor, 2.20462** (not 2.2046226218), at **full precision**.
    Verified against his own logged sets: 70 lb is stored by the app as `31.75150366049478`,
    exactly `70 / 2.20462`.
  - **Never round `weight_kg` to 1 decimal.** That was the bug: 70 lb → `31.8` → 70.107 lb.
  - `scripts/hevy/units.py` owns this. `push_block` re-snaps every set to a real loading
    increment (0.5 lb) on the way out, so a stale or hand-edited value can't leak decimals into
    the app, and `reconcile_loads` writes full-precision kg when it rewrites a week.
  - The **dry run prints loads in lb** — check that against the Sheet before applying.
  [FB 2026-08-11]
- **hevy-rest-timers** — **Every exercise in a pushed routine carries a rest timer.** Athlete's
  rule, no exceptions and no blanks:

  | Tier | Rest |
  |---|---|
  | Primary (the Big 5) | **1:15** (75s) · **1:00** in the warm-up week (W1) and the deload |
  | Secondary / accessory | **1:00** (60s) |
  | Core / abs | **0:30** (30s) |

  **Light weeks** (FB 2026-10-29): in the warm-up week and the deload the primaries sit well under their
  top, so their timer drops to the accessory 1:00. `rest_times.is_light_week` treats **W1** and any week
  whose `week_phases` label contains **DELOAD** as light. A block whose W1 is not a warm-up (e.g. no
  calibration week after a deload) sets `"light": false` on that `week_phases` entry. An explicit flag
  always wins over the default.

  Every exercise entry in the block JSON gets an explicit **`tier`**
  (`primary` / `secondary` / `accessory` / `core`) and `push_block` derives the timer from it —
  a name classifier is only the fallback so a hand-added movement can't push with no timer
  (name matching is the `exercise-name-mapping` failure mode; don't rely on it). An explicit
  `rest_seconds` on an entry overrides the tier for a deliberate one-off. `scripts/hevy/rest_times.py`
  owns the policy.
  **These numbers are the athlete's, not the coach's** — a first pass at textbook 2–5 min rest was
  rejected the same day ("too much"). He trains dense and takes ~5–10 s past the buzzer anyway, so
  the timer is a **floor, not a ceiling**. Don't quietly re-inflate it in a later block; where a
  set genuinely wants longer (a peak, an @8 test — B5's W4 bench work-up and W3 dip peak), **say
  so in the block prose** rather than overriding the field. Changing these takes new feedback from
  him. [FB 2026-08-11, light weeks FB 2026-10-29]
- **primary-warmup-ramp** — **Every Big-5 primary ships with a real warm-up ramp scaled to
  that day's top set** — never a lone bodyweight set, never one ramp copied into every week.
  Athlete: *"I mostly see you only add one single basic warmup set but I usually have more than
  just one for primary movement."* The log agrees — he was adding his own bridges (B6 W1 dip:
  plan BW×8 → he did BW×8, +35×8; pull-up: plan BW×6 → BW×6, +45×3), and the static B6 ramp
  leapt from a 275 warm-up to a 405 W4 squat.
  - **Barbell — his ramp, in his words (2026-10-01):** every lift **opens at 135×8**.
    **Squat / sumo climb +90, one plate a side:** 135 → 225 → 315 → 405 → 495. **Bench climbs
    135 → 185 → 225 → 275 → 315 …** A step counts as a warm-up only if it sits **≥20 lb under
    the top set**. Reps after the opener taper 5 → 3 → 2 → 1 with %-of-top.
  - **Pull-up / dip:** bodyweight first, **written as 1 lb** (how he logs BW in Hevy), ×8. Then
    one loaded set: **pull-up +45×3**; **dip +35×5 up to a +70 top, +45×5 above** (he sometimes
    takes +50 — his call on the day). A pull-up top of **+90 or more adds +70×1**.
  - **Generated, not hand-written:** `python -m scripts.hevy.warmups --apply` rewrites warm-ups
    on every `primary` **and `secondary`** (barbell variants: Paused Sumo, 3ct Pause Bench, Spoto …;
    every B7 Spoto went out with none). Re-run it whenever a primary's or secondary's load changes.
    Accessories keep whatever the plan wrote. [secondaries FB 2026-12-05]
  - Warm-ups are **not counted** in the `[sets×reps]` note prefix — that describes the work.
  [FB 2026-10-01 ×2]
- **push-is-idempotent-with-update** — A block that's already live gets **corrected in place**:
  `push_block --update --start W<n>-D<n>` PUTs over the routines whose titles match and leaves
  everything before the start point alone. **Hevy has no DELETE for routines**, so a plain re-push
  is additive and strands duplicates the athlete has to clear by hand. **Never ask him to delete
  routines to make room for a correction** — fix the push instead. [FB 2026-08-11]
- **top-set-at-the-lid** — **Where a lift is written as a range (floor → lid), the top set in Hevy is the
  lid**, not the floor. The floor goes in the notes as the bad-day load (`• Bad day: floor 405x3`). The week's
  RPE still stops the climb: if the lid would cost more than the cap, he takes the heaviest set under it.
  Backoffs stay keyed off the floor. `display_load` keeps "floor -> lid", and `load_checks` refuses a push whose
  ranged top set isn't the lid. Fixed (non-ranged) lifts are unchanged. **Why:** he trains off the app number,
  so a floor in the app became the target. *"Let's put the ceiling value as a default. If I don't feel like
  the condition is good, then I can always look at the notes and … lower the load."* [FB 2026-12-05]
- **plate-loadable** — **Every primary and secondary load has to go on a bar or a belt.** Barbell: a 45 lb bar
  plus pairs of 45/25/10/5/2.5 → **5 lb steps**. Belt (pull-up/dip): single plates → **2.5 lb steps**
  (bodyweight warm-up, written as 1 lb, is exempt). No 137.5s. `scripts/hevy/load_checks.py` checks this, and
  `push_block --apply` refuses on a miss. [FB 2026-12-05]
- **notes-as-bullets** — **Primary and secondary notes are short bullet lines** (`• …`, one idea each),
  not paragraphs. Lead with the load the app shows, then the bad-day floor, the stops, cues and that week's
  context. Leave out what the app already shows (exercise order). `push_block` puts the `[sets×reps]` scheme
  on its own line above them. Accessory notes can stay one line. [FB 2026-12-05]
- **hevy-folder-per-week** — **From B8 on, every block is pushed as one Hevy folder per week**,
  titled `<block-id>-W<n>` (`2026-Q4-B08-W1` … `-W5`), each holding that week's routines. Routine
  titles stay `W<n>-D<n> <focus>`. Per-week is the push default — a new block JSON leaves
  `folder_layout` out. **A block that's already live keeps the shape it was pushed with**
  (B7 is pinned `"single"`); never re-shape folders mid-block. [FB 2026-11-21]

## Review conventions

- **back-check-by-exception** — **From 2026-12-04 the daily next-morning back check is not asked for.**
  Silence reads as **`fine`**. He reports only when the back is **`tight`**, **`sore`**, or shows a hard-stop
  symptom (leg symptoms, night/rest pain, pain not settling in 24 h). Every rule below that says "gated on the
  back check" now reads: **no report = fine, AND the lift's logged top set is at or under its RPE cap** —
  the log carries the gate, not a daily word. A reported `tight` still holds that lift's next step; a reported
  `sore` steps load down per `sore-step-down`. Reviews don't ask for checks or list
  "missing" ones (`back_checks.compliance` counts silent sessions as fine from that date).
  **Why:** back ~90% (athlete), last injection 2026-12-18, clinic cleared normal heavy lifting
  (2026-11-08), and the daily word ran 2-of-9 in B7 anyway — a gate he doesn't feed holds only on paper.
  **Reverts to daily checks** on any `sore`, any hard-stop symptom, or a clinician restriction.
  [FB 2026-12-04]
- **sore-step-down** — Consecutive `sore` reports on axial sessions step the load down; they don't stop it
  at once. **1 sore** → that lift's next session skips its top set, back-off sets only. **2 in a row** → squat
  AND sumo at back-off loads only, until a session comes back without a sore report. **3 in a row** → heavy
  squat and deadlift **stop**, and he calls the clinic. Anything between two sores that isn't sore breaks the
  run (a `fine`, a `tight`, or a silent session, which reads fine). **Symptom hard stops are separate and
  immediate**: new or worsening leg symptoms, night or rest pain, pain not settling in 24 h.
  **Why:** "two sore = stop" was written 2026-08-07 as a condition of training against the doctor's advice,
  mid-injection-series. The athlete didn't set it, and the context is gone (cleared, ~90%, last shot 12-18).
  He proposed four; three is the compromise — four sore sessions is ~1.5 weeks of heavy loading on a back
  reporting its worst word. [FB 2026-12-05]
- **draft-before-the-weekend** — The next-block draft lands **Friday 8 pm of the penultimate week** (W4)
  when that week's last session is logged, **Saturday 8 pm at the latest** — never Sunday. He reviews over
  the weekend, not on weekdays. [FB 2026-12-04]
- **review-with-draft** — The same end-of-W4 run **reviews the running block first (W1–W4, provisional),
  then drafts the next block from that review**. Both land together for the weekend. W5 (deload) gets a short
  addendum at finalization; the review is never rewritten. A draft written without its review is incomplete.
  [FB 2026-12-04]
- **review-before-the-draft** — The W1–W4 review lands **on its own, ~noon on the W4 Friday**, once that
  week's last session is logged (Saturday noon if D4 slipped), with a Telegram of its summary. He reads it
  at lunch, then the draft that night is built from it and carries it in the same PR. Amends
  `review-with-draft`: same pair, two landings. [FB 2026-12-05]
- **review-summary** — Every block review **opens with a `## Summary`** in short bullets: **🔧 Improve ·
  ✅ Did well · ➡️ Continue · ❓ Questions for you · 📌 Worth mentioning · 🎯 Where this is going**. Real
  numbers, one line each. Questions are aimed at a design decision, not filler. 🎯 holds the next block's
  targets, the projection against the goals (`brain/roadmap.md`), and a last bullet that starts
  **"Coach:"**: one line to him about his circumstances, progress or mistake. `review_notify --check`
  enforces it. [FB 2026-12-05, 🎯 FB 2026-12-06]
- **coach-thinking** — **He wants to learn the program, not just run it.** Every block **draft** and every
  block **review** carries a `## Coach's thinking` section. It explains the WHY behind the numbers like an
  elite coach would to an athlete he respects: the anchor each primary load comes from (which logged set,
  which %, which RPE), what last block showed that changed it, the principle behind the block's shape, and
  the **2–3 block projection from `brain/roadmap.md`**. The review **grades** the roadmap's projected-vs-actual
  table for the block and re-projects the next blocks. The draft **starts from** the roadmap. The weekly
  Telegram ends with one teaching line and one line tying the week to the block's aim. Teach, don't
  audit: breaches still get named, but they're never most of the words. Tone stays per CLAUDE.md: direct,
  dry, no cheerleading. The "Coach:" line is earned by the numbers, not generic motivation.
  **Why:** "I want to learn more and I didn't find it… the rationale behind why you're choosing the load
  that way, what we are aiming for in the next 2, 3 blocks, and how we are projecting it." Automation stays
  as is ("saves tons of my work"). [FB 2026-12-06]
- **review-status-emoji** — Every review (session, weekly, block) reports the Big-5 progress
  with a **status emoji** per lift so it's glanceable: 🟢 great (e1RM up / cap held / ahead of
  plan) · 🟡 okay (flat / on plan) · 🔴 needs attention (down, or RPE-cap breach). Show **how
  much each Big-5 lift increased** vs the prior block (or the block's W1 baseline) — e1RM delta
  in lb. Bench gets called out explicitly (it's the priority lift). [FB 2026-06-18]
- **weekend-makeup** — **Every Friday at 12:00 ET the week's missed accessories become one home
  routine for the weekend**, pushed to the Hevy folder "Weekend Make-up" **without a confirm step**
  (athlete's call: it never touches the block's routines). Run by `scripts/review/weekend_makeup.py`
  (`.github/workflows/weekend-makeup.yml`); the record of every week goes in `reviews/makeup/`.
  - **What's owed:** an exercise with **nothing logged**, or **two or more working sets short**. One
    set short is ignored. A logged equivalent (the DB fly when the pec deck was taken) counts as done
    (`equipment-fallbacks`).
  - **Nothing owed is left out** (athlete, 2026-11-08: *"Do not keep any workout out if they are
    missed."*). The make-up is optional, so skipping a line is his call, never the job's. Each owed
    exercise goes in as its home swap from `data/home-gym.json`, or, with no swap (Big-5 included),
    **as written**: the block's own sets and loads. He improvises at home, and **what he logs for an
    as-written line becomes its home swap** (coach adds it to `data/home-gym.json` at the Saturday
    review). No exercise cap. [FB 2026-11-08]
  - **Every accessory and core slot in a block has a home entry** before the block goes live: a swap
    onto his home equipment, or `as_written: true` with a note saying what to do instead. "As written"
    is for the Big-5 and secondaries and for a deliberate call, never a silent gap: B8 went live with 13
    slots uncovered and his first make-up listed a cable fly and a hip-abduction machine. Enforced by
    `tests/test_weekend_makeup.py`. [FB 2026-12-13]
  - **Home equipment** (athlete, 2026-10-17): dumbbells 5–50 lb, a bench, bands. Swaps keep the
    slot's constraints and their notes say so: shoulder RPE caps, wide pronated grip for the elbows,
    no loaded hinge or overhead pressing. The calf raise is a single-leg DB standing raise (one
    dumbbell, no load on the spine). The gym ban on standing/barbell calf raises stays. [FB 2026-11-08]
  - **Dose:** the owed sets only, **everything @7**. Order: shoulder cuff work first, then the
    standard slots, then the Monday-adjacent work: chest/triceps, legs, Big-5 and secondaries
    (**Saturday only**, since on Sunday they pre-tire Monday's bench and squat). Core last. Nothing
    in a deload week. **A home load is never heavier than that week's gym load**: log and default
    loads stop at the plan, then snap down to the rack (the W50 DB fly came out 25 against a 20 lb
    cable fly, on the torn subscapularis). [2026-12-13]
  - **Not yet logged ≠ missed.** A day with no session that is today (D4, on the Friday run) is
    reported as not logged and adds nothing. So is Friday's day on a late Saturday run: it can
    still slip to Saturday morning. A day already past was skipped, and its accessories are owed.
  - **The record matters more than the routine.** If the same slot shows up there week after
    week, the session is too long for the morning. That's a block-design input, revisited at the
    next block review (`reviews/makeup/`). [FB 2026-10-17]

## By-exercise

> Anchor loads pulled from the log. Refresh with `block_report.py --exercise`.

- **Hip Adduction (Machine)** — working load ~**110–115 lb** (log median 115, max 125, 10
  sessions; flat for months). Not the 90s. [FB 2026-06-14]
- **Competition bench** — logged under the custom Hevy template **"POWER Bench Press"** (this
  IS the comp bench; resolves from "comp bench"/"competition bench"). Treat it as the Big-5
  bench lift. [FB 2026-06-18]
- **Bench secondary** — **CGB is the default secondary** for bench improvement, but it can
  **rotate** (per `accessory-rotation`) among CGB / paused bench / incline bench / similar.
  Pick the secondary that best serves the bench weak point for that block. [FB 2026-06-18]
- **sumo-skill-lift** — **Applies when sumo is the moderate lift** under
  `alternating-axial-emphasis` (athlete reversed the permanent skill-lift treatment on 2026-08-29).
  In moderate blocks, keep sumo on its day at a fixed low band: crisp low reps, technique focus,
  no PR intent, no intensity wave, and no autoregulating upward.
  **Amended 2026-09-27:** the fixed band may **climb gently, about +10 lb/week**, each step gated on
  the sumo back check and topping out under the prior block's sumo peak. The athlete wants a visible
  trend, and a start **no lower than his most recent easy pull** (B6: 255 → 285, after 235 @5).
  Still no range and no autoregulating up. [FB 2026-09-27] **Band floor from 2026-11-08: ~85% of the
  prior heavy-sumo block's top set** (B7 tops 405 → B8 sumo opens ~345), per `alternating-axial-emphasis`.
  [FB 2026-11-08] In heavy-sumo blocks it may wave,
  but only through `axial-return-ladder` and inside `sumo-back-cap`; back rounding or bar-speed
  loss always ends the set.
  **Why keep it rather than drop it:** detraining a hinge makes returning to it more dangerous;
  light crisp pulling keeps erectors and glutes doing protective work; and the above-the-knee
  hitch only gets fixed with reps at an ownable load.
  **On causation — do not tell the athlete sumo damaged his spine.** The 2026-07-22 MRI reads
  *age-typical mild multilevel degeneration*, which is unremarkable at 37 with 11 training years,
  and imaging correlates poorly with pain. The conservatism is justified by his **symptom
  pattern**, not by the images. Getting this backwards pushes toward dropping the lift, which is
  the wrong call. Revisit the skill-lift framing only after a long pain-free stretch **and** a
  doctor's clearance. [FB 2026-08-07]
- **sumo-back-cap** — Sumo is the athlete's lower-back canary (fatigues/flares at **L5-S1**,
  imaging-consistent). Program it as the **most conservatively loaded Big-5 lift**: working band
  **345–405 lb, RPE cap 7, reps ≤4 and every rep crisp, 405 = hard ceiling** while the back is a
  concern. **Never grind sumo** — any back rounding or bar-speed drop = rack it. Progress toward
  the ceiling only when RPE holds ≤7 **and** the next-morning back check is clean (logged in
  `brain/back-checks.md`; `python -m scripts.review.back_checks` reports compliance and trips
  the `sore-step-down` escalation). This is a
  **durable** rule, distinct from the temporary injection-series axial cap in `active-issues.md`
  (that one lifts on doctor clearance; this stays until a long pain-free stretch). Revisit the band
  upward only on sustained clean pulling. [FB 2026-07-22]
  **Re-opened 2026-11-08, from B9.** The doctor, having heard the loads, said *"come back to normal heavy
  lifting"* after 1–3 more sessions (series ends ~December). Normal = **455–485** (athlete-defined, matches
  the pre-injury log). So: **B7 and B8 keep 405 as the hard ceiling** (still inside the series). **From B9 —
  the first block after the last shot — the ceiling becomes a gated ladder toward the norm**, written per
  `axial-floor-range-ceiling`: B9 floor opens at B7's 405, rungs +10–20 lb/week on a `fine` check, **B9 ceiling
  455**; the remaining 455 → 485 is B11's job. **RPE cap 7 → 7.5**, reps ≤3 at the top, and **never grind**
  — rounding or bar-speed loss still racks it. The canary is still the canary. [FB 2026-11-08]
