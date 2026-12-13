# Feedback Log

> Your voice correcting the program design (athlete → coach). Append-only: I add entries
> here when you give feedback, and **promote the durable ones to
> [`reference/programming-rules.md`](../reference/programming-rules.md)**, which the
> block-design skill is bound to consult. Nothing here is ever rewritten.
>
> **Levels:** `block` · `exercise` · `load` · `general`. Tag each entry with one or more.
> Log new feedback via the `feedback` skill (or just tell me).

---

### 2026-10-01 (later) · general · Big-5 warm-up ramp — his exact steps

**Feedback (athlete):** *"Start the barbell movements at 135 lb for 8 reps. For squats or sumo,
I usually increase by 90 lb, which is one plate on each side. For the bench, I typically progress
to 185 lb, then 225 lb, and so on. For pull-ups and dips, check the history. I usually start with
body weight (1 lb), then add 35 lb, or sometimes 45 lb or 50 lb for the first warm-up set."*

**Verified (Hevy):** pull-up — every 2026 session with a ramp is BW(1 lb)×5–8 → **+45**×3–5,
plus +70/+90×1 ahead of +90/+100 tops. Dip — **+35** ahead of 45–70 tops (Jul–Sep 2026),
**+45/+50** ahead of 75–105 tops. Bodyweight is entered as **1 lb**, not blank.

**What changed:** my first generator picked plate landmarks by %-of-top (135/225/315/365
for a 405) and put bodyweight at 0. Replaced with his steps: +90 for squat/sumo, 185 → 225 →
275 for bench, 135×8 opener everywhere; BW at 1 lb; pull-up +45 (+70×1 from a +90 top), dip
+35 to a +70 top and +45 above.

→ rules: `primary-warmup-ramp` (rewritten)

---

### 2026-10-01 · general, exercise · Big-5 warm-ups · 2026-Q4-B06

**Feedback (athlete):** two notes on the B6 routines in Hevy. (1) The `[sets×reps]` prefix on
the exercise note counted the warm-up — the dip read **[5×8]** for BW×8 + 4×5. Leave warm-ups
out. (2) *"I mostly see you only add one single basic warmup set but I usually have more than
just one for primary movement."*

**Verified (Hevy, Mar–Sep 2026):** median logged warm-up sets — squat 1.5, sumo 2, bench 2,
pull-up 2, dip 1 (and his lightest bar sets often go unlogged, so the real count runs higher).
His shape: squat/sumo 315 → 365 → 415 ahead of a 455; bench 135×8 → 185×5 ahead of 235;
pull-up BW×8 → +45×2–5; dip BW×8 → +35–45. **B6 so far:** the plan gave dips and pull-ups a
single BW set and he added his own bridge both days (dip +35×8, pull-up +45×3). The squat/sumo/
bench ramps were one fixed ramp pasted into every week, so W4 jumps 275 → **405** squat and
185 → **275** bench.

**Root cause:** tooling. (1) `_notes_with_scheme` counted all sets and read reps off the first
one — the warm-up. (2) Warm-ups were hand-written once per block with no relation to the top set.

**Actions taken:** prefix now counts working sets only (top set + backoffs read
`1×3 @7 + 4×4 @6`); new `scripts/hevy/warmups.py` generates each primary's ramp from that
day's top set; wired into `designing-training-block` and `amending-live-block`; tests added.
Rule promoted.

→ rules: `primary-warmup-ramp`

---

### 2026-09-05 · general, exercise · equipment substitution is not non-compliance

**Feedback (athlete):** *"I have limited time at the gym, and there are only a few machines, so if
they're all allocated / full, then most of the time I go for the alternative movement like: Reverse
Pec Deck machine → DB Rear Delt Fly. I will do that time to time only when the machine/tool are not
available."*

**Context — I flagged this wrong.** On 2026-09-05 I read the Sep 3 session, saw *Rear Delt Reverse
Fly (Dumbbell) @28* where the plan says *Reverse Pec Deck @110*, and raised it as a plan/log
disagreement needing an `exercise-name-mapping` fix. **There was no disagreement.** Verified:

| | Sessions | Loads |
|---|---|---|
| Rear Delt Reverse Fly (**Machine**) — the prescribed movement | 3 in B5 (7 in 120 d) | **100 · 100 · 115** against a prescribed **110** |
| Rear Delt Reverse Fly (**Dumbbell**) — the fallback | 1 (Sep 3) | 28 |

`OVERRIDES` already resolves "reverse pec deck" → `Rear Delt Reverse Fly (Machine)` correctly. He
has been **on prescription**, and the one odd session was a busy-gym fallback. I generalised from a
single session and called compliant work a data problem.

**The same pattern across B5, now that I know to look for it:**

| Slot | Prescribed, and run on plan | Fallback taken when occupied |
|---|---|---|
| Rear delts (D3) | Rear Delt Reverse Fly (Machine) 100–115 | DB Rear Delt Fly 28 (Sep 3) |
| Lat Pulldown (D3) | Lat Pulldown (Cable) 180–190 | Natural Grip Lat Pulldown 165 (Aug 20) |
| DB Shoulder Press (D2) | Shoulder Press (Dumbbell) **70, on plan, Aug 18 + Aug 25** | **Barbell OHP 115 (Aug 11, Sep 1)** |

**This partially retracts a 2026-09-05 call.** I listed the barbell-OHP-for-DB-press swap as one of
three "caps run hot", framed as ignoring the shoulder rule. He ran the prescribed DB press at the
prescribed 70 in **two of four weeks**; the two barbell weeks are very likely the 70s/75s being
taken. **The movement swap was probably forced and my framing was unfair.** What is *not* retracted:
taking it to **@9.5 against a @7 cap**. A forced implement change does not carry the RPE cap away
with it — and of the three flags, this is the one where the fallback is genuinely worse for the
injury (a barbell fixes the hands and forces the shoulder through an arc it can't choose, which is
precisely why dumbbells were prescribed for a shoulder with two partial-thickness tears).

**Root cause (mine, systemic):** the log was being read as *"what he chose to do"* when it is
really *"what he did with the equipment that was free."* Every log-grounded rule — `loads-from-logs`,
`sheet-load-sync`, `exercise-name-mapping` — silently assumed the first. A fallback session in a
slot then looks like drift, a mapping bug, or defiance, and the correct response to all three is
different from the correct response to a busy squat rack.

**Second-order bug this would have caused:** `reconcile_loads` anchors on the median of the last 3
sessions in a slot. A slot mixing a 110 lb machine fly with a 28 lb DB fly produces a meaningless
anchor and would have rebased the prescription toward the fallback. Nothing in the sync knew the
difference between a movement and its stand-in.

**Actions taken:** (1) promoted `equipment-fallbacks`; (2) amended B5 W5–W6 so every
machine-dependent accessory carries a **named fallback with its own load**, since the athlete
follows a written number reliably and improvises one badly (`clinical-override` corollary);
(3) corrected the W5-D3 Reverse Pec Deck note, which wrongly told him the plan and his log
disagreed; (4) recorded the OHP retraction above.

**Still on him, unchanged:** sumo 295 against a written 275, and WPU @8.5 against an @8 hard stop.
Neither is an equipment story — the bar and the pull-up belt were his own choice.

→ rules: `equipment-fallbacks`

### 2026-08-29–30 · block, load · graded return and alternating axial emphasis

**Context:** the Aug 28 clinic visit cleared *"start with a 25% weight increase and see how it
goes."* The athlete chose to use the step in B5 W4 rather than wait for B6: *"I WILL DO 280 for W4
for both SUMO and SQUAT. period."* He then corrected the load to **275** for practical plate loading
and asked for 315; 315 was declined because it is +40% from 225, outside the reported clearance.

**Applied:** W4 squat and sumo **275**; W5 deload **225**. The cap stays absolute. On Aug 31,
bench runs first and the morning gate is fine → 275, tight → 225, sore → no squat. Sep 4 sumo
uses 275 only if the squat ran as planned.

**B6 targets:** squat 445, sumo 365. Verified against the Hevy log:

| Lift | Sessions | Median | Max | Last real load before the cap |
|---|---|---|---|---|
| Low-bar Squat | 47 | **425** | 485 | 465x3 @7.5 (2026-07-27) |
| Sumo Deadlift | 48 | **415** | 485 | 405x3 @7 (2026-07-31); 365x4 @6 (2026-08-07) |

The destinations are returns, not PRs. The exposure is the ramp from 275, so each rung requires a
fine next-day back check; tight holds the rung and two consecutive sore readings stop axial work.

**Block structure:** *"one block will hit Heavy squats
while moderate [sumo], and the other block will hit the heavy Sumo while moderate squat."*
Adopted as `alternating-axial-emphasis`: only one axial lift peaks per block. This reverses the
Aug 7 decision to keep sumo permanently as a skill lift; skill-lift treatment now applies when
sumo is the moderate lift.

**Back check:** first entry logged for the Aug 28 session: **tight**, read ~18 hours after the
injection. Clean-window checks now gate further progression.

**Actions:** amended W4/W5 and re-pinned holds; updated the block/clinical record; logged the
check. Hevy and Sheet updates still require the credentialed workflows.
→ rules: `axial-return-ladder` (new), `alternating-axial-emphasis` (new), `sumo-skill-lift`
(amended), `masked-pain-load-cap`

---

### 2026-08-21 · exercise, load · equipment limits and conservative re-entry loads

**Feedback (two decisions):**

1. **Seal Row · Floor Press · Pin Press · Safety Squat Bar Squat are equipment-blocked**, not
   rejected on merit — "it doesn't have an environment or setup for those four movements, so I
   can't add this one now for a long time unless I move the gym." LA Fitness lacks a seal-row
   bench, a rack setup for floor/pin pressing, and an SSB.
2. **Front Squat and High-bar Squat stay squat secondaries** — "as long as we keep it
   conservative on the weight load."

**Why this matters:** the first four had been sitting under role `Not for me`, which reads as
preference and loses the reason. The coach had re-pitched Seal Row and Floor Press across three
consecutive turns because nothing recorded *why* they were out. They now carry an
`equipment_block` flag rendering as **"No — no equipment"**, so a gym change is a one-flag
revisit instead of a rediscovery, and until then they stop being suggested.

**Grounded (Hevy):** High-bar Squats — 25 sessions, median top **345 lb**, max 375, last trained
**2025-12-08**. Front Squat — 3 sessions ever, 135 lb (2023) and 115×5 (2025-12-23). Low-bar sits
at 405 median / 465×3 as recently as 2026-07-27. The gap is the point: converting a high-bar
re-entry off the low-bar number would put him near 345 on a lift he hasn't touched in ten months,
with a back under treatment.

**Still standing:** the underlying need Seal Row was picked for — chest-supported rowing with zero
lumbar load while the back is treated — is real and now unmet in this table. It's served outside
it by Chest Supported Incline Row (DB) and Iso-Lateral Row (Machine), both already in his log.

**Actions taken:** (1) `equipment_block` column + derived verdict; (2) notes on all six rows record
the reason; (3) new rule `secondary-first-exposure`.
→ rules: `secondary-first-exposure`, `secondary-rotation`

---

### 2026-08-21 · general, exercise · movement library drives block design

**Feedback:** Build the barbell movement library into a table that block design actually pulls
from — primaries, secondaries and accessories — instead of picking secondaries from memory.
The athlete set the `Role` on all 77 movements himself in the Sheet's **Movement Library** tab.

**Two semantics he specified, and they differ:**
- **Secondary = the complete set.** If a movement isn't in the library as a `Secondary` for
  that lift, it is not a legal choice for the secondary slot.
- **Accessory = a subset.** The library holds only the *barbell* accessories — "optional but
  good to have". DB/cable/machine accessories are still chosen under `accessory-rotation`.

**Root cause it fixed:** `secondary-rotation` carried a hand-written pool list that had drifted
from the training log — it named a "3-1-0 Tempo Squat" with zero logged sets while omitting six
variants with real history. Same class of bug as sheet-derived loads: a list maintained by hand
beside the data it describes.

**Actions taken:** (1) roles synced from the Sheet into `data/movement-library.csv`;
(2) the secondary pool is now *derived* from the movement's pattern, and the rotation verdict
from role + medical status + the running block, so neither can contradict the role beside it —
one editing pass had already produced 21 self-contradicting rows; (3) added
`export_movement_library --pools`, the view block design reads; (4) `secondary-rotation` now
points at the library instead of listing pools.

**Also decided:** Conventional Deadlift enters the **Deadlift secondary** pool. The athlete
first proposed alternating it with sumo as a *primary* each block; that was declined and he
agreed — conventional is more lumbar-demanding than sumo with the back under trigger-point
treatment, it doesn't address the past-the-knee hitch (the rack pull does), and alternating
primaries halves specific exposure on the lift the 235 kg target is measured against. As a
secondary it earns its stimulus without costing sumo specificity. Earliest exposure B7, and
`Blocked — medical` until clearance.
→ rules: `secondary-rotation`

---

### 2026-08-11 · exercise, load · Hip Thrust re-anchored — 4th `exercise-name-mapping` catch
**Feedback:** *"Yes, re-anchor it. I will do it with Smith this time as well."* (Coach had
surfaced that B5's Hip Thrust was programmed as a first exposure when the log said otherwise.)
**Verified (Hevy):** a bare **"Hip Thrust"** resolves to stock template `92B8C7E1` — **0 logged
sessions**. His actual history sits under two other templates: **Hip Thrust (Barbell)**, 6 sessions
2023, median **225**, max **275×12**; and **Hip Thrust (Smith Machine)**, `291ABA92`, **225×8** on
2026-05-26. So the block's "0 logged sessions → W1 is empty-bar pattern work" premise was a
**mapping bug, not a training fact** — it prescribed 45 lb to someone who has done 275×12.
**This is the fourth instance of `exercise-name-mapping`** (after Reverse Pec Deck / Incline DB
Press, Paused RDL, and the Spoto/Larsen orphans). The pattern is now unambiguous: **"no log
history" is a mapping bug until proven otherwise**, and it fails in the most expensive direction —
silently, and toward under-prescribing.
**Re-anchored on the Smith (his call): 205 → 225 → 225 → 245, deload 185**, 3×10 (W4 3×8 @7.5).
W1 sits at 205 not because he's weak on it but because it's ~2.5 months since he last did the
pattern; W2 lands on the 225 he logged. W4's 245 is a real step and is **gated on a clean next-day
back check** — it's still a loaded hip extension on a back under treatment, and the anesthetic
means a bad lockout won't announce itself. Added `"hip thrust" → Hip Thrust (Smith Machine)` and
`"barbell hip thrust" → Hip Thrust (Barbell)` to `OVERRIDES` so the empty template can't be
resolved to again.
→ rules: `exercise-name-mapping` (4th instance), `loads-from-logs`, `accessory-progression`

---

### 2026-08-11 · block, exercise, general · a bench secondary on D3, and correcting a block that's already live
**Feedback (2 parts, alongside the load/rest fix logged below):** (1) *"Just for Block 5, on D3,
could we add any secondary movement for bench or any shorter related workout? I don't want to
change anything else — everything looks good, just my opinion."* (2) *"Do I need to delete the
Block 5 trainings from my end, or can you do it by yourself? Tell me what to do."*

**(1) Granted — CGB — with the cost stated rather than glossed.** Chosen because it's his default
bench secondary per the rules, he has **20 logged sessions** (median 205, max 235), close grip
means **less shoulder abduction** than a comp grip (the least provocative barbell press for two
partial-thickness tears + bursitis), and it trains the **lockout**, a live bench weak point.
**But it is a third weekly pressing exposure, on dip day, the morning before Spoto** — and B5 had
already pulled Incline DB Press off D4 to *reduce* pressing on that shoulder, so this partly walks
that back. Contained instead of refused: **165 / 175 / 175 / 185 / 135, 3 sets, hard @7**, held
flat at 175 in W3 because the **dip peaks that week on the same day**, marked **`hold`** so the
Saturday sync can't chase it up to the 205 median, and **first thing cut if Spoto's top set runs a
full RPE heavy two weeks running.** Deliberately **not** given `cap-is-a-target` treatment — it's
support work, and the whole point is that it doesn't compete with the three lifts that are
striving. Tier `secondary`, so it carries the 1:00 rest timer.

**(2) No — and he should never have to.** The push was **additive-only** (POST, skip-if-exists),
so correcting a block already in the app meant either duplicates or hand-deletion — and **the Hevy
API has no DELETE for routines at all**, so "just delete and re-push" was never even available.
Added `--update` (PUT over the matching title, keeping the routine's existing folder) and
`--start W1-D3` (leave already-trained sessions alone). 19 routines corrected in place across two
passes; no duplicates, no new folder, W1-D1 (already trained, routine since removed from the app)
untouched. **The right answer to "should I delete it?" is always no — fix the push, not his
Saturday.**

**Note on the rest times, for the record:** an earlier pass this same day shipped textbook 2–5 min
rests before his rule landed, and he rejected them immediately ("this is too much"). His numbers
are now the standing default (`hevy-rest-timers`). The one caveat kept — in the block prose, not
in the field — is that the timer is a **floor, not a ceiling**, and the W4 comp-bench work-up to
@8 is worth ignoring it for: an under-rested double reads heavier than it is, and B4's defining
miss was peaking **@6 against an @8 allowance**.
→ rules: `push-is-idempotent-with-update` (new); `hevy-rest-timers`, `sheet-load-sync` (the
`hold` clause), `secondary-rotation`, `accessory-day-interference`

---

### 2026-08-11 · load, general · Hevy push — load fidelity + rest timers · Block 5
**Feedback (2 parts):** (1) *"For weight load, please match with the google sheet. I don't want
the two decimal points for the load — you put 70.11 lb for pullup on day 2 week 1, it should be
just 70."* (2) *"Please put the rest time. Rule: primary movement 1 min 15 sec · secondary or
accessories 1 min · core/abs 30 seconds."*

**Both verified — he's right on (1), and (2) was simply never being sent.**

**Root cause of the 70.11 — a unit bug, in two layers.** Hevy stores every set in **kg** and
converts for display, so what he sees in the app is a round-trip, and the round-trip was lossy:
- The block JSON stored `weight_kg` **rounded to 1 decimal**. 70 lb went in as `31.8`, and
  31.8 kg comes back out as **70.107 lb** → the app renders "70.11".
- Hevy's conversion factor is **2.20462**, not the 2.2046226218 this repo used. Confirmed
  against his own log: a 70 lb pull-up *he* entered is stored as `31.75150366049478`, which is
  `70 / 2.20462` to the last digit. Using the "correct" constant would still have been ~0.0001
  lb off, and `reconcile_loads` was re-introducing the 1-decimal rounding every Saturday.

The Sheet was never wrong — `export_block` snaps to the 5 lb grid on display, so the Sheet said
70 while the app said 70.11. Same underlying number, two different amounts of honesty about it.

**Actions taken:**
1. **`scripts/hevy/units.py` (new)** — lb↔kg on Hevy's own factor, at full precision, plus
   `normalize_kg()`, which re-snaps any load to a real 0.5 lb increment before it goes over the
   wire. Defensive: a stale or hand-edited kg value can no longer leak decimals into the app.
2. **`push_block`** now normalizes every set's weight on the way out, and the **dry run prints
   loads in lb** (with the tier and rest timer per exercise) so the push is checkable against
   the Sheet before it's applied. `--json` still dumps the raw payload.
3. **`reconcile_loads`** writes full-precision kg instead of `round(lb / KG_TO_LBS, 1)` — the
   weekly sync can't put the decimals back mid-block.
4. **`scripts/hevy/rest_times.py` (new)** — the rest policy above, resolved from an explicit
   **`tier`** on each exercise entry (`primary`/`secondary`/`accessory`/`core`), with a name
   classifier only as a fallback so a hand-added movement can't push with a blank timer.
5. **`brain/current-block.json` rewritten** — all **382 sets** across all 20 B5 routines
   re-stored at exact loads, and a `tier` added to all 130 exercise entries.
   **Verified: every set now displays as a whole pound in the app and matches the Sheet string
   exactly; every exercise carries a timer.** Previously: 0 exercises had a rest timer at all.

**Caught while in there (unrelated to the feedback, flagged to the athlete):** **Leg Press** was
prescribed 315–365 against a 585 log anchor — deliberately, for the medical ROM rule — but was
**not marked `hold`**, so Saturday's sync would have auto-raised it to 540→630 and silently
undone a medical restriction. This is the exact case the `hold` clause was added for after the
Back Extension catch on 2026-08-07, and it was missed on the *same* block. Held now.
Also noted: **Hip Thrust is not a first exposure** — it's logged under "Hip Thrust (Barbell)"
(2023, up to 275) and "Hip Thrust (Smith Machine)" (2026-05-26, 225), so the block's
"0 logged sessions → empty bar in W1" premise is a name-mapping miss (`exercise-name-mapping`),
not a real gap. Left as-is pending a coaching call.
→ rules: `hevy-load-fidelity`, `hevy-rest-timers` (both new); reinforces `sheet-load-sync`
(the `hold` clause) and `exercise-name-mapping`

### 2026-08-07 · block, general, exercise · accessory balance + muscle coverage · Block 5
**Feedback (5 parts):** (1) D1 is leg- and tricep-heavy, and has too many accessories — drop
one. (2) D3 is too thin. (3) Every day should carry at least one abs/core accessory.
(4) *"Are we targeting all the primary muscles across D1–D4?"* (5) Balance accessories
between D1 and D2 to cover all primary muscles — noting the rest days (Wed between D2/D3,
weekend between D4/D1).

**Coach's audit (the answer to #4): no, we weren't.** Running the coverage check across all
four days exposed three genuine holes and one lopsided day:
- **Lateral delts** — nothing trained them. Presses cover front delts; face pull + reverse
  pec deck cover rear. The lateral head had zero direct work.
- **Biceps** — Concentration Curl had been cut for the window, leaving no direct biceps work.
  Pull-ups and rows don't cover it.
- **Core** — existed on D2 only.
- **D1 was carrying 4 accessories (2 legs + 2 triceps) while D3 carried 3.** Triceps were
  over-served (pushdown + skullcrusher + dip + three bench variants); D3 was the thinnest day
  in the block.
- **Calves: still uncovered, deliberately.** Zero logged history, no Big-5 carryover; not
  worth a slot during a medical window. Named here so it's a decision, not an oversight.

**Verified (Hevy) before prescribing** (`loads-from-logs`): Lateral Raise (Dumbbell) median
**40**, max 50, 68 sessions · Concentration Curl median **38**, max 45, 93 sessions.
Lateral raise prescribed at **30–35, deliberately below the log median** — the 2026-07-28 MRI
shows subacromial bursitis and 60–120° abduction is exactly this movement's arc. Capped at
shoulder height, high rep. A load anchored on the log would have been wrong here; the injury
overrides the median, and that's the one case where `loads-from-logs` yields.

**Actions taken:** D1 → 3 accessories (dropped Skullcrusher for triceps redundancy, moved Hip
Thrust to D3, added Side Plank). D2 gained Lateral Raise. D3 gained Hip Thrust + Dead Bug
(3 → 5 accessories). D4 gained Concentration Curl + Bird Dog. Core is now on all four days as
**four distinct patterns** — anti-lateral-flexion (D1) / anti-rotation (D2) / anti-extension
(D3) / spine-neutral endurance (D4) — rather than the same movement repeated.

**Note on D1↔D2 balance (#5):** they can't be equalized by accessory *count*, and shouldn't
be. D1 carries two primary lifts (9 primary sets) vs D2's one (4). At 3 vs 5 accessories the
two days land at ~18 vs ~19 total working sets — balanced by **volume**, which is what
actually costs recovery. Also, D1→D2 is back-to-back into pull-up day, so D1 structurally
can't hold back or biceps work; that constrains what balance is even possible.
→ rules: `core-every-day`, `muscle-coverage-audit`, `loads-from-logs`

---

### 2026-08-07 (evening) · block, load, general · doctor orders 4 weeks off heavy — B5 axial work rewritten light
**Event (athlete, after the pain-clinic visit):** got the lower-back injection — 4–5 sites,
described as a **"freezing" injection** to loosen the muscle. **No shoulder injection**; the doctor
palpated it and said it's okay. **The doctor was shocked he's still lifting heavy and recommended
stopping heavy lifting for 4 weeks.** Athlete: *"He recommended completely stopping, but I kinda
don't agree. I still need to do light lifting — when I got injured with my actual powerlifting
coach we still did very light lifting and it helped heal the area."* Asked for the coach's opinion
before any change.
**Coach's answer — agreed on the principle, sided with the doctor on the decision.** Graded loading
does beat rest for low back pain; complete rest would be the wrong prescription, so his instinct is
sound. But three things he hadn't weighed: (1) **they're probably not disagreeing** — "heavy" to a
clinician who just learned about 465 lb squats means the 465, not a 185 lb technique squat, so the
fix is to *ask him literally* on 08-14, not to overrule him; (2) **he was shocked, meaning he didn't
know until now** — every plan since 07-03 was built without that fact, so this is a considered
response to new information, which makes it weightier not lighter; (3) **complying costs almost
nothing** — squat was already capped and flat in B4, sumo already demoted by the athlete's own call,
and bench/pull-up/dip don't load the back, so the real cost is four weeks of light squats he'd
largely conceded already.
**Pushed back on him directly:** his self-defined "light" has a documented failure rate — B4 W1 sumo
planned 345 → pulled **425**; squat backoffs hit **@8.5** under a cap written to stop exactly that.
He follows a number on a page; he does not generate one in the moment. So the light work is
prescribed numerically, not as a vibe.
**Corrected the injection record:** "freezing" = **local anesthetic**, 4–5 sites → reads as a
**trigger-point injection** treating myofascial pain, not the disc. This file had called the series
**corticosteroid** since 2026-07-06 and that may have been wrong throughout — flagged for him to
confirm the agent. Also corrected his mechanism story (muscle relaxation doesn't meaningfully
decompress a disc; trigger-point injections break a pain–spasm cycle). **Training conclusion
unchanged and stronger** — anesthetic numbs harder and faster than steroid dulls, so
`masked-pain-load-cap` binds *more*.
**Changes to B5** (athlete approved "write them now at the conservative end"): squat 435–465 @7.5 →
**185–245 ×5 @6 ×3**; sumo 345–365 @7 → **185–225 ×3 @6 ×3**; **Paused RDL and Paused Low-bar Squat
CUT** for the window; Weighted Back Extension moved D4 → D2 and held at **bodyweight through W2**
(the trigger points are in those exact muscles); **bench/pull-up/dip untouched** — no shoulder
injection means `masked-pain-load-cap` doesn't bind them. Flagged that the **bench arch is lumbar
extension under load** and to moderate the arch before the weight. Also flagged that a palpation
("he touched it and said it's okay") is **not** a clearance and doesn't override the 07-28 MRI.
**Deliberate rule break:** `primary-backoff-volume` no longer holds for B5 squat/sumo — a medical
restriction outranks a volume rule. Recorded as `clinical-override` so it isn't read as drift.
**Follow-up same evening — athlete negotiated the numbers.** Three requests + two answers:
- **"225 lb minimum for squat and sumo — I'll be depressed with 185, it's too light."** *Granted,
  with a trade.* 225 is ~48% of his 465 and ~46% of his 485 pull — genuinely light either way, and
  adherence is a real variable: a plan he finds demoralising is a plan he cheats. But it's given as
  a **flat load with no weekly ramp**, so the ceiling *drops* from the planned 245. Higher floor,
  lower ceiling, zero creep vector. Framed that way to him explicitly.
- **"Can we do the dumbbell RDL? Just thinking out loud."** *Declined.* He already hinges on D4
  (light sumo); a second loaded hinge on D2 is precisely what was removed. Offered the thing he
  actually wants instead: **Seated Leg Curl** (48 logged sessions, median 115) — posterior chain
  with zero spinal loading. Concentration Curl dropped to make room; pull-ups carry the biceps.
- **"Can we make more reps since it's light weight?"** *Declined — second time this suggestion has
  come up and been declined* (first was sumo, 2026-07-22). Backs fail on the **fatigued** reps:
  brace fades and the lumbar rounds at the end of a long set no matter how light the bar. The lever
  is **load and SETS, never reps.** Compromise that gives him the volume he's after: squat gets a
  **4th set** of the same crisp fives, every set started fresh. Sumo stays 3×3 — it's the lift that
  flares his back, and a deadlift set costs more lumbar exposure per rep than a squat set.
- **"Can we strive even more on bench/pull-up/dip since I'll have more energy?"** *Declined.* The
  strive plan is already aggressive; recovery isn't one pool you reallocate; and the limiter on
  bench and dip is the **shoulder** (two partial tears + bursitis), which fresh legs don't help.
  Redirected: the real prize is finally **hitting @8 in W4** instead of B4's @6.
- **Injection agent:** athlete confirms **anesthetic only** — "steroid is the next option if this
  isn't working." Confirms the trigger-point read and means a steroid escalation is still ahead.
- ⚠️ **The instruction escalated on re-telling** — first "stop the heavy lifting for four weeks",
  then "he said I need to completely stop working on any of the exercises." Those are different
  instructions. **Unresolved; flagged for confirmation.** Logged as an explicit **athlete override**
  in `active-issues.md` with escalation triggers, same treatment as the 2026-06-13 comp-bench call.
  He is substantially right that pull-ups/dips/bench don't load the lumbar spine — but he is now
  training against medical advice, and that's recorded rather than smoothed over.
→ rules: `clinical-override`, `masked-pain-load-cap` (extended to local anesthetic)

### 2026-08-07 · block, exercise, general · B5 direction — strive selectively, sumo becomes a skill lift
**Feedback (athlete, designing B5):** "Sumo deadlift is something I don't want to strive for — I
just want to do it to keep the technical form. I think it's still valuable and beneficial. If you
don't think that way, let me know." Plus: be very conservative because sumo fatigues his lower
back a lot and *"I see a degradation from the MRI, and I think sumo has some impact on that,
right?"* Squat conservative this block (injections today 2026-08-07 and Fri 2026-08-14, then
done), strive later. Bench: strive slowly. Pull-ups and dips: strive. **Big 5 movements and their
days are fixed — don't replace or move them.** Rotate some secondaries and accessories; use logged
history for loads, best-guess for never-logged movements since the weekly sync corrects them.
**Coach agreement:** keep sumo — argued *harder* for keeping it than the athlete did. Detraining a
hinge makes the return more dangerous, light crisp pulling keeps erectors/glutes doing protective
work, and the above-the-knee hitch only gets fixed with reps at an ownable load. Demoted to a
**skill lift**: fixed 345–365 band, crisp triples, @7, 405 untouched, no PR intent.
**Coach correction #1 — sumo did not cause the MRI findings.** The 2026-07-22 report reads
*age-typical mild multilevel degeneration*; at 37 with 11 training years that's an unremarkable
spine, and imaging correlates poorly with pain. Corrected because the belief matters: if he thinks
sumo is grinding his discs down, the logical end of that is dropping the lift, which is wrong. The
conservatism is justified by his **symptom pattern**, which stands on its own.
**Coach correction #2 — there is no recent shoulder imaging.** He said the MRI shows no bench
issue and partial shoulder-tendon damage; those are two different studies. The 07-22 MRI is
**lumbar only**. The shoulder finding is a **2025-07-18 ultrasound**, 13 months old, and the
re-ordered shoulder MRI still hasn't happened. He's benching on year-old imaging. Strive anyway —
but not on a false belief that a recent scan cleared him.
**Coach correction #3 — the squat cap lifts on doctor clearance, not on the series ending.** He
expected to "go back next week." Built a W3 gate instead: capped track by default, release track
documented, unlocked only by a clinical answer. Athlete chose this option.
**Grounded (Hevy):** B4 comp bench peaked **250×2 @6** against an @8 allowance — the block's one
clear miss, and the origin of `cap-is-a-target`. Paused RDL ran **265–275×5 with backoffs @8.5**,
a heavy second hinge on the back being protected → cut to 225–245 @7 in B5.
**Tooling (third `exercise-name-mapping` instance):** `paused rdl` pointed at the stock
`Romanian Deadlift (Barbell)` — 55 sessions but abandoned since 2026-02-20 — while his live custom
`Paused RDL` template has 60 sessions through 2026-07-28. Anchor read 225 instead of 275. Fixed,
plus `weighted back extension` / `back extension` aliases for the re-introduced movement.
**Actions:** designed B5 (`2026-Q3-B05`); new rules `sumo-skill-lift`, `cap-is-a-target`,
`masked-pain-load-cap`; fixed the RDL + back-extension mappings; re-anchored six accessories off
the log; dropped Iso-Lateral Row and Hip Adduction (both `accessory-day-interference` violations
that ran all of B4).
→ rules: `sumo-skill-lift`, `cap-is-a-target`, `masked-pain-load-cap`, `exercise-name-mapping`

### 2026-08-07 · load, general · sync the Sheet to the training log — weekly
**Feedback:** "If the Google Sheet says 70 lb for leg extension but my training log average is
120 and my recent log is 140, the Sheet needs to be adjusted to match the log. Also, a new
exercise I hadn't really done — lower back extension — went in at 1 lb, but I can do 90 now,
so it needs adjusting. **Weekly**, the Sheet should update itself accordingly."
**Verified (Hevy, `block_report --exercise`):**
- **Leg Extension** — B4 programs **90–100 lb** (W5 deload **70**, the exact number he quoted).
  Log: median **140**, max **165**, 16 sessions; recent 135 / 145 / 140. The Sheet is **~50 lb
  light**. His recollection was right, if slightly conservative.
- **Weighted Back Extension** — log runs 25 → 70 → 90 → 90 → 70 → **1** (2026-07-17) → 45. Both
  the 1 lb and the 90 are real entries, so the placeholder story checks out. Not in B4 (it was
  cut for Incline DB Press), so nothing to correct there — the pattern is what matters.
**And it generalizes — he under-reported the problem.** A full sweep of B4 found **six** drifted
accessories, not one: Leg Extension +50, Reverse Pec Deck +55, DB Shoulder Press +20, Meadows Row
+20, Concentration Curl +18, Incline DB Press +15.
**Root cause 1 (tooling gap):** `loads-from-logs` binds only at *design* time. A block is frozen
the moment it renders to the Sheet, so five weeks of real training never feed back. There was no
in-block correction path at all.
**Root cause 2 (tooling gap), found while building it:** six plan names didn't resolve to the
template he actually logs under, so they read as "never trained" — Tricep Pushdown (he moved off
that template in Jan 2026 → `Triceps Extension (Cable)`), Reverse Pec Deck, Incline DB Press,
Spoto Bench + Paused Larsen (both pointed at generic `Bench Press (Barbell)` instead of his own
templates, orphaning their history), and 3-1-0 Tempo Squat (he logs 3-0-0). This is why the
Sheet could sit 55 lb light on Reverse Pec Deck unnoticed, and why B4 labelled Incline DB Press
"NEW" when he has **66 logged sessions** of it.
**Actions:** (1) new `scripts/sheets/reconcile_loads.py` — diffs plan vs log, rewrites the weeks
still ahead, re-renders the Sheet; (2) wired into the Saturday review so it runs **weekly** per
his ask, with the drift summary in the Telegram narrative and the weekly snapshot; (3) fixed the
six `OVERRIDES` mappings — all 20 B4 exercises now resolve; (4) rules `sheet-load-sync` and
`exercise-name-mapping`.
**Coach guardrails (deliberate, and he should know):** only **accessories** auto-adjust. Primaries
and barbell secondaries are reported but never rewritten — their loads come from the intensity
wave and from injury caps that *intentionally* sit below the log. The live case proves it: sumo's
log anchor is **385** while `sumo-back-cap` holds it at 345–405 @7 with a hard ceiling, and a
mid-block run showed the log at **425** against a capped plan of 365. An auto-chase there would
have quietly undone the back restriction. Past weeks are never rewritten, and corrections scale
the whole exercise by one factor so the wave and the W5 deload keep their shape.
**Timing note:** B4 is in W5, so there are **zero** weeks left to correct — the drift report is
the deliverable now and it feeds the B4 review + B5 design. The weekly sync starts biting in B5.
→ rules: `sheet-load-sync`, `exercise-name-mapping`

### 2026-07-13 · general · validate reps on data pull — catch mis-logged reps
**Feedback:** In B4 W1 D1 (comp bench, 2026-07-06) I accidentally logged **50 reps instead of 5**
on a backoff set. That should have been caught. When you pull the data, verify the reps are
plausibly punched — don't let an obvious mis-log through.
**Verified (Hevy `data/logs/sessions/`):** the set is `195x50 @6` (`POWER Bench Press`,
15c7a94a…), sitting between three legit `195x5` sets. Left unguarded it Epleys to a **~520 lb**
comp-bench e1RM vs the real 266 — and `block_report.py` picks the best set **by e1RM**, so the
phantom set silently becomes the reported PR and poisons any review touching that window.
Across the *entire* log the only real set above 12 reps is a single 20-rep squat rep-out (2023),
so a rep count over ~20 on a Big-5 lift is a reliable mis-log signal (a trailing-digit slip).
**Root cause (tooling gap):** the report had no rep-sanity check — it trusted every logged rep.
Same class of bug as `loads-from-logs`: the numbers were only as good as the raw log.
**Actions:** added a rep-sanity guard to `block_report.py` — working sets above `--rep-ceiling`
(default **20**) are treated as mis-logs. **Revised 2026-07-13 (athlete: correct, don't exclude):**
the athlete wants the obvious slip *fixed*, not dropped — "the rest were 5 reps, just the one set
was 50, you can tell it's an accident and correct it to 5." So the guard now **auto-corrects**: it
infers the intended reps from the plausible **same-weight sibling sets** that session (`infer_reps`)
and uses the corrected set in the numbers, listing the fix under `corrected` (✏️ `195x50 → 195x5`).
It only **excludes + flags** when there's no same-weight sibling to infer from (never guesses).
Verified: comp-bench e1RM stays honest at 255, exactly one correction across all history, zero
false positives, fallback-to-flag confirmed. New rule `log-rep-sanity`. **Note:** raw JSON still
mirrors Hevy (correction is at read time, self-healing if the app is later fixed); a hand-edit to
the JSON isn't durable (`--full` re-pulls the 50), which is why the fix lives in the report layer.
→ rules: `log-rep-sanity`

### 2026-07-22 · load, exercise · Sumo Deadlift · conservative L5-S1 cap
**Feedback:** Sumo is the lift that fatigues/flares my lower back — specifically around **L5-S1**,
which is where the pain and next-day soreness show up. Want to be **really conservative** with it.
Initial instinct was to add reps and/or drop load a few pounds.
**Coach correction:** more reps is the *wrong* lever for a fatigue-prone back — injury on deadlifts
happens on the fatigued reps (brace fades, lumbar rounds), and higher reps = more cumulative load +
more reps done tired. The conservative lever is **lower load, LOW reps done fresh, every rep crisp,
stopped short.** Not "lighter for 5s."
**Grounded (Hevy, `block_report --exercise "Sumo Deadlift" --recent 30`):** most recent sumo =
**405×3 @6 (2026-07-03)**; prior = 485×1 @9 (2026-06-26). Median 445 / max 485 over the window.
Athlete recalled the last session as "345×4 @5-6" — **not in the log** (unsynced or misremembered);
the logged 405×3 @6 confirms 405 is a comfortable, already-hit load, so it anchors the ceiling.
**Imaging-consistent:** MRI (2026-07-22) shows the L5-S1 mild bulge + endplate hypertrophy +
foraminal stenosis exactly where he feels it.
**Decision (athlete-confirmed):** durable sumo band **345–405 lb, RPE cap 7, reps ≤4 & crisp,
405 = hard ceiling** while the back is a concern; hard stop on any back rounding or bar-speed drop.
Creep toward 405 only if RPE stays ≤7 **and** the next-morning back check is clean. Distinct from the
temporary injection-series axial cap (that one lifts on doctor clearance; **this one is durable** —
sumo stays the most conservatively loaded Big-5 lift until a long pain-free stretch).
**Actions:** new by-exercise rule `sumo-back-cap`; added a next-day back check on sumo days;
updated `active-issues.md` (Lower back) and `current-block.md` (B4 sumo wave dropped to the band).
→ rules: `sumo-back-cap`

### 2026-07-04 · general · RPE targets must match the Hevy ladder
**Feedback:** Hevy's RPE picker only offers **{6, 7, 7.5, 8, 8.5, 9, 9.5, 10}** — there is no
6.5, and nothing below 6. Prescribing @6.5 or @5.5 gives me a target I can't actually select
or log.
**Surfaced:** finalizing B4 — the draft carried @6.5 (calibration tops + backoffs) and @5.5
(W5 deload) targets; **53 off-ladder values** in total.
**Actions:** (1) snapped B4's `brain/current-block.json` onto the ladder — deload / sub-6 → **@6**
(the loggable floor), submax @6.5 backoff/calibration → **@6** (round *down*, keep it submax);
(2) new rule `rpe-hevy-ladder`. The deload stimulus comes from the **load drop**, not a sub-6 RPE.
Not a tooling bug — a design-knowledge gap; the rule now binds `designing-training-block`.
→ rules: `rpe-hevy-ladder`

### 2026-07-03 · block, general · secondary rotation for the three barbell lifts
**Feedback:** Rotate the *secondary* movement for squat, bench, and deadlift across blocks —
**0–2 per block, coach's discretion.** Don't force it: hold a secondary if I still need to
work the same one. This is separate from `accessory-rotation` (accessories + 1–2 new
movements); it governs only the **secondary slot for the three barbell lifts.** Pull-up and
dip are not included. Approved rotation pools:
- **Squat secondary:** 3-1-0 Tempo Squat · Paused (low-bar) Squat
- **Bench secondary:** Spoto Bench Press · Larsen Press (No Feet) · Close Grip Bench (CGB)
- **Deadlift secondary:** Paused Deadlift · Romanian Deadlift (RDL) · Paused RDL

**Also (tooling):** the Plan-tab Sheet now colour-codes each barbell lift's primary + secondary
with one shared tint (squat yellow / bench lavender / deadlift coral). These pool names were
added to `_LIFT_FAMILIES` in `export_block.py` so a rotated-in secondary still colours right.
**Interpretation confirmed with athlete:** scope = barbell-lift secondary slot only; count =
0–2/block at coach discretion.
**Action:** new rule `secondary-rotation`.
→ rules: `secondary-rotation`

### 2026-06-29 · load, general · primary backoff volume (squat + sumo)
**Feedback:** Backoff volume on primary squat and primary sumo runs low in the plan — I
always end up doing one more backoff set than programmed. Program more backoff. Top sets
are fine as-is; this is a backoff-only change.
**Verified (Hevy, B3 `data/logs/sessions/`):**
- **Low-bar Squat (D1)** — did **3 backoff sets every week W1–W4**, even when the sheet
  programmed 2 (W1 plan 2→did 3; W2 plan 3→3; W3 plan 2→3 @174.6kg; W4 plan 2→3 @183.7kg).
  i.e. 3 is the real standing volume, not 2.
- **Sumo Deadlift (D4)** — 3 backoff sets W1–W3 (W3 plan 2→did 3 @183.7kg), then **dropped
  to the planned 2 at W4 peak** (top was a 220kg @9 single — backed off the backoff when
  the top set went maximal). So: 3 backoff except when the top set is a near-max single.
**Action:** new rule `primary-backoff-volume`. **Revised 2026-07-01 from a volume analysis**
(athlete asked to ground the number in history, not lock a flat 4). Per-session working-set
counts across all logs (139 squat / 163 sumo / 83 bench sessions) show his real norm:
squat 5 working (4 backoff), sumo 4 (3 backoff), bench 5 (4 backoff; 5–8 early 2026) — each
tapering one set at the heavy peak. Final scheme (backoff, W1–W5): **squat 4·4·4·3·3, sumo
3·3·3·2·3, comp bench 4·4·4·3·3** (bench +1 vs B3 as the priority lift). Reproduces his B3
squat/sumo set counts; not a flat guess. Top sets untouched.
→ rules: `primary-backoff-volume`

### 2026-06-29 · block, general · accessory expansion / shock (1–2 new per block)
**Feedback:** I want a bit more stimulus variety — expose a couple of new accessory or
secondary movements each block to expand the muscle groups I train and give the body a
little shock. Don't switch too much: primaries stay as they are, and most accessories
carry over. Just intentionally surface 1–2 genuinely new movements per block.
**Action:** extended `accessory-rotation` — each block deliberately introduces 1–2 *new*
accessory/secondary movements targeting an under-trained group, while keeping ≥1 carry-over
per slot and primaries fixed. The design skill must name which 1–2 it added and the group
each expands.
→ rules: `accessory-rotation` (extended)

### 2026-06-18 · general, block · mindful accessory rotation
**Feedback:** When designing a new block, rotate accessories *mindfully* — don't swap every
accessory each block. Rotate only a few, so I get variant exposure over time without losing
continuity. I don't want to do the exact same movement for years. Variants can be: same
target muscle, different implement (e.g. dumbbell → cable → machine), OR more specific
targeting (e.g. "back" generally → rear delt specifically next time). Primaries (Big 5)
don't rotate — only accessories, and only some of them.
→ rules: `accessory-rotation`

### 2026-06-18 · general · accessory day-interference
**Feedback:** Accessories must not impair the *next* training day. With the schedule
D1 Mon / D2 Tue / D3 Thu / D4 Fri: D1→D2 and D3→D4 are back-to-back (no rest), so be
mindful that **D1 and D3 accessories don't compromise D2 and D4**. D2→D3 has Wednesday as a
rest day, so **D2 accessories are unconstrained** — "I don't care what accessory I do on D2."
→ rules: `accessory-day-interference`

### 2026-06-18 · load · implement-swap load conversion (web research)
**Feedback:** When rotating an accessory to a different implement, don't guess the new load.
Check the workout CSV (source of truth) for what I lifted on the original, then **web-research
the equivalent load on the new implement** so the suggestion is realistic. Example: if I did
cable row at 15 lb, look up what a 15 lb cable row converts to on the machine before
prescribing the machine version.
→ rules: `loads-from-logs` (extended with implement-conversion step)

### 2026-06-18 · general · Big-5 priority + bench focus
**Feedback:** Keep driving the Big 5 (squat, bench, deadlift, pull-up, dip). **Bench is my
current weakest — prioritize improving it.** Bias block design toward bench progress (frequency,
volume, variant selection, supporting accessories) without neglecting the others.
→ rules: `big5-priority`

### 2026-06-18 · exercise · comp bench = "POWER Bench Press" + bench secondaries
**Feedback:** "POWER Bench Press" is the custom Hevy template I made for the **competition
bench** — that's my comp bench, treat it as the Big-5 bench. **CGB is a great secondary** for
bench improvement, but I'm open to other secondaries too (paused bench, incline bench, etc.).
**Actions:** repointed exercise_map overrides comp/competition/power bench → "POWER Bench
Press" (d8218be2); block_report now labels it "Comp Bench (POWER)" and dropped the unused
stock Bench Press (Barbell) entry; recorded comp-bench + bench-secondary notes in
programming-rules.
→ rules: `big5-priority`, by-exercise (competition bench, bench secondary)

### 2026-06-18 · general · review format (Big-5 delta + status emoji)
**Feedback:** In reviews, show **how much I increased** on each Big-5 lift (vs the prior
block / baseline), and add a **status emoji** so I can see at a glance whether I'm doing
great / okay / bad on each lift.
→ rules: `review-status-emoji`

---

### 2026-06-14 · load, exercise · Weighted Dip · Block 3
**Source:** Mid-block review (coach-surfaced, athlete to confirm).
**Finding:** B3 dip top sets were planned at BW+25-40, but the Hevy log shows actuals of
BW+45×6@6 (W1) and BW+70×6@7 (W2) — i.e. he trains dips ~30-35 lb heavier than programmed,
at on-target RPE. Same root cause as the adduction case: dip loads were sheet-derived, not
log-derived. Reinforces `loads-from-logs`. Recalibrate dip prescriptions off the log (anchor
~BW+70 working, progress gradually per `accessory-progression` — though dip is a primary
Big-5 lift here, so it can progress faster than an accessory).
→ rules: `loads-from-logs`

### 2026-06-14 · load, exercise · Hip Adduction · Block 3
**Feedback:** The suggested Block 3 load dropped into the 90s; I train this at ~110–115.
Loads should be based on my actual training logs whenever possible.
**Verified (Hevy):** Hip Adduction median **115 lb**, max 125, over 10 sessions — flat at
115 for months. The 90s were wrong.
**Root cause:** Block 3's JSON was built from the planning sheet's numbers, not the Hevy
log. A tooling gap, not just a memory gap.
**Actions taken:** (1) extended `block_report.py` with `--exercise` to pull real working
loads; (2) promoted rules `loads-from-logs`; (3) corrected B3 adduction to ~115 (W3–W5).
**Note:** said "abduction" but meant adduction (the D3 machine accessory).
→ rules: `loads-from-logs`

### 2026-06-14 · general · accessory RPE convention
**Feedback:** I usually don't log RPE on accessories. Unless I explicitly enter RPE 9 or
higher, assume accessory work is around RPE 7–8.
→ rules: `accessory-rpe`

### 2026-06-14 · general · accessory progression
**Feedback:** Accessory progression should be more gradual than primary/secondary lifts.
Still progress over time, but not aggressively — no default +5 lb every week.
→ rules: `accessory-progression`

### 2026-09-05 · block, load · PR review corrections · 2026-Q3-B05

**Feedback:** athlete confirms 365 lb was deliberate: mentally valuable after time away
from heavier lifting, with confidence in his own body awareness. Accepts the two rendering
findings: include the existing 275×3 backoffs, label W5 peak and W6 deload.

**Log check:** 90-day squat history: 13 sessions, median 425 lb, max 480 lb; latest
Aug 31 top working load 275×5 @6. History is context, not new clearance.

**Actions:** retain the 365×3 prescription as a specific athlete decision; record it in
current-block and active-issues. Fix missing exercise occurrences in the Sheet exporter,
add per-week phase overrides and correct the summary. No standing progression rule changed.

→ rules: one-off B5 exception to `axial-return-ladder`; no new general rule.

### 2026-09-24 · general, block · whole-body sessions · bridge + 2026-Q4-B06
**Feedback:** "For each workout I want to target the whole body, not necessarily distribute effort
evenly across every muscle. I can focus more on the chest or push, but ultimately I aim to hit all
the major muscle groups. I noticed that Thursday's session today omitted the lower-body workout
entirely, which is why I added the leg press."

**Verified (Hevy):** bridge Thu 09-24 ran exactly the written upper-only day (Dip, CGB, Pulldown, Reverse Pec
Deck, Face Pull, Dead Bug) plus an off-plan **Leg Press 415×10 ×3**. Leg Press over the last 90 days: 6 sessions, median **405**, max 415. So 415 was his normal working
load, not a reckless one. The problem was that it was unplanned and came the day before the sumo 225
read, during the baclofen course.

**Root cause:** a design gap, not an athlete one. `muscle-coverage-audit` checks coverage
**across the week**, so a day with no lower body passed as long as another day had quads. The
coach flagged the leg press as "off-plan", but the plan was what had the hole.

**Actions taken:** (1) new rule `whole-body-every-day`; (2) bridge Friday: Leg Press 315 →
**Leg Extension 130×12 ×3** (quads already took the Thursday press), pushed to Hevy with
`--update --start W1-D2` and verified in the app; (3) B6 amended before its push: **D1 +
Iso-Lateral Row 125→130** (no pull on Monday) and **D3 + Leg Extension 130→140** (no lower
body on Thursday), both pinned `hold`, with a per-day coverage table added to
`brain/current-block.md`. B6 isn't in Hevy yet, so nothing else to push.
→ rules: `whole-body-every-day`

### 2026-09-25 · general · blank RPE on main lifts · bridge
**Feedback:** "If there is no RPE set, you can assume it's below 6, roughly around 5." Asked
because bridge Friday's sumo 235×3 ×3 had no RPE; he confirmed it was **@5**.
**Why it fits:** Hevy's RPE ladder starts at 6 (`rpe-hevy-ladder`), so a blank is the only way to
log an easy set. The coach had been treating it as a gap. The weekly review's narration printed
"⚠️ Top sets missing RPE", which was wrong under this convention.
**Scope decision:** applied to primaries and secondaries. Accessories keep `accessory-rpe` (blank =
7–8, his 2026-06-14 convention). That's a direct conflict, so it goes back to him to confirm.
**Actions taken:** (1) rule `blank-rpe-below-6`; (2) `scripts/review/narrate.py` now reports blank
top sets as "read as below @6 (~@5)" instead of warning, and the `weekly_metrics.readiness`
comment is updated. Tests: 40 passed. (3) Friday sumo re-read as 235 @5.
→ rules: `blank-rpe-below-6`

### 2026-09-27 · block, load · squat peak, sumo start, landmine floor · 2026-Q4-B06
**Feedback:** (1) Back check: "lower back seems to be fine eventually" (after the Sep 25 sumo).
(2) Landmine press minimum should be **50 lb**; 25 is too light. (3) "I usually hit 475 or 485 for
the peak and this block's peak is 405, about 80%. I'm worried I'll lose strength, skills, form or
tempo." He asked for a **range depending on the day**, a **minimum load** for each day, and the
**range and ceiling in the notes**. (4) Sumo is too light at the start. He likes the slight weekly
climb and is fine with squat-now, sumo-next-block, but not with the starting point.
**Interpretation note:** the transcription read "minimum load for squats … at least 15 lbs … right now
it's 25". The only 25 lb press load in B6 is the Single Arm Landmine Press (plates on the sleeve), and
15 < 25 doesn't parse, so this was read as **landmine, 50 lb**. Confirm with the athlete.
**Verified (Hevy):** DB Shoulder Press ran 70/hand (B5), so 50 lb of plates on a single-arm landmine is
conservative. Sumo: 235×3 ×3 @5 on 09-25, 295×3 @6 on 09-04 and 09-11. Squat: 90-day max 480 and median
425 as of 09-05; B5 top 365×3 @6.
**Actions taken:** back check logged *fine* (medicated). B6 amended before its first push:
squat W2–W4 → floor/range/ceiling **365→385 · 385→405 · 405→435**, with W1 315 fixed (still medicated).
Sumo **255 · 265 · 275 · 285 · 235** (was 225 · 275 · 275 · 275 · 225). Landmine **50 · 50 · 55 · 55 · 50**.
New rule `axial-floor-range-ceiling`; `sumo-skill-lift` amended (a gentle gated climb is allowed).
→ rules: `axial-floor-range-ceiling`, `sumo-skill-lift` (amended)

### 2026-09-27 · general · blank RPE on accessories
**Feedback:** "For accessories that have a blank RPE, you can treat them as 5 or less." This answers
the open question from `blank-rpe-below-6`: a blank now means below the app's @6 floor on every lift.
**Actions taken:** `accessory-rpe` revised (blank = @5 or less, replacing the 2026-06-14 "7–8").
`blank-rpe-below-6` no longer carves out accessories. The `designing-training-block` skill wording is updated.
→ rules: `accessory-rpe` (revised), `blank-rpe-below-6`

### 2026-09-27 · general · blank RPE, by context (replaces the two entries above)
**Feedback:** "Ignore what I just said… use your common sense." (1) If the first one or two sets are
rated (@6–7) and the last one or two are blank, that's a mistake: read them as about the same RPE.
(2) If no set of the exercise is rated, it's @5 or less, and he'll probably raise the load next time and
rate it. (3) If the load went up and it's still blank, it's @5, because the app has no number below 6.
**Actions taken:** `accessory-rpe` and `blank-rpe-below-6` are replaced by one rule, `blank-rpe`, which
covers every lift. The weekly review now uses `effective_rpes`: a trailing blank carries the last
logged RPE (shown `*`), an exercise with nothing rated reads `@≤5`, and the cap flags use the
effective value. Three tests added (43 pass).
**Open (asked):** a *leading* blank (set 1 blank, set 2 rated) currently takes the next logged value.
→ rules: `blank-rpe`
**Answered 2026-09-27:** (1) A leading blank reads as the next set, which confirms the default. (2) "For the
backoff, I usually put the RPE, so if it is blank, it probably meant RPE 5 or less." A blank set lighter than a
rated set is now the floor (@5 or less), not carried. `effective_rpes` is updated and has a 4th test.

### 2026-10-02 · load · week-1 recalibration · 2026-Q4-B06
**Feedback:** "Fix the landmine load… apply those RPEs with my current load on week 1 as the source of
truth, and let's recalibrate. Before you make any change, double-check with me." The proposal covered
seven exercises. Approved: landmine 35/40/40/35 (from 50/55/55/50), pulldown 150/155/155/135, reverse pec
deck 100/105/105/90, Iso-Lateral Row 115/115/120/105, Pallof 20/20/20/15, concentration curl 40/40/40/35.
**Declined, with reasons:** Spoto (W1 @8.5 was a poor-sleep day, and the triples from W2 should sit on
target) and BSS (12 reps were a logging mistake; at 10 the RPE holds). **No D1 trim:** "I don't want to
drop any workouts." The pushdown and side plank stay.
**Verified (Hevy):** landmine 45×10 @8/9/9.5; pulldown 165×12 @7/8/9.5; rear-delt fly 115×15 @7/8.5/9.5;
Iso-Lateral Row 125/arm @7.5/8.5; Pallof 25 @7.5/8/9; concentration curl 40×10 @7/8/8.5.
**Process note:** he wants a confirm step before any plan change. Propose first, then apply. That's
already the norm for Hevy writes; it now applies to plan edits too.
→ rules: none new (`loads-from-logs`, `blank-rpe` applied)

### 2026-10-12 · block · load · "too conservative" — mid-B6 retrospective · 2026-Q4-B06
**Feedback (2026-10-08):** "I think I was too relying on you and all the movements are too conservative
and my performance for all the primary movements are decreasing." Approved 2026-10-12: "Yes. let's update them."
**Verified (Hevy, 2023 → B6 W2):** not all decreasing. Squat and sumo are down under the medical cap. Bench is
~295 e1RM in 2023, 2025 and B5, so flat for three years. Pull-up is flat since 2023 (BW+90×5 then, BW+90×3 now).
Dip is the only lift on new ground (BW+105×3). B6 W2 top sets for squat, bench and sumo logged @6 against
@7–7.5 written. Accessories logged @8.5–9.5. Sessions ran 80–120 min against a 60-min cap.
**Root cause:** the caps written for the B1–B3 overshoot stayed after he started under-reaching (B4 on).
**Actions taken:** B6 W3–W5 re-pushed (see `brain/current-block.md` → Amendments 10-12): bench W3 range to
265, bench W4 range to 295, pull-up W4 @8.5 BW+95–100, accessories 2 sets stopping at @8 (@7 on the
shoulder slots). Two coach corrections are recorded there: bench was written as a range rather than a
straight 265 on the RPE re-check, and the holds were left alone because they never governed primaries.
**Open (B7 design):** no calibration week after a deload. Every primary gets a floor plus "work up to @8"
weekly from W2. A primary 1+ RPE under target goes up the next week. Pull-up and bench need a new
stimulus. Proposed, not yet ruled.
→ rules: `accessory-effort-cap` (new), `whole-body-every-day` (dose wording amended)

### 2026-10-17 · general · exercise · weekend make-up for missed accessories · 2026-Q4-B06
**Feedback:** "Every Friday around noon, I want to … collect all the exercises that I missed due to the
time … create the routine … so I can work on those missing exercises at home over the weekend before
starting the next week." Answers to the design questions: home has **dumbbells 5–50 lb, a bench, bands**
("you can replace the dumbbell or other workout, e.g. rear delt fly machine → rear delt dumbbell fly");
time zone **EST**; **push it automatically**; **"ignore it if only 1 set is missed."**
On the push-back that repeat misses mean the session is too long: "I was actually sleeping a little late
these days, 11:30pm, and have little time for workout … I will adjust it. Don't worry. We can revisit if
this continues for the next block."
**Verified (Hevy):** B6 W3 missed Chest Fly (Machine) on D1, Reverse Pec Deck on D3 and Concentration Curl on
D4, all with nothing logged. Everything else got at least its planned sets. W2 missed six (pushdown, side
plank, lateral raise, face pull, CS row, concentration curl). Home-swap loads from the log: DB rear-delt fly
median 25 (19 sessions), DB fly 25–28, concentration curl 40.
**Actions taken:** `scripts/review/weekend_makeup.py` + `.github/workflows/weekend-makeup.yml` (Fri 12:00 ET),
`data/home-gym.json` (equipment + swap table), make-up sessions excluded from the gym week so a home load never
anchors a gym prescription, 23 tests. B6 W3's make-up pushed by hand the same day.
→ rules: `weekend-makeup` (new)

### 2026-10-18 · load · block · squat back to normal progression · 2026-Q4-B06
**Feedback:** "We should more thrive the squat load to go back to my norm. Don't push 385lb for W4 squat."
Chose, from three options: **W4 floor 415 → work up to @8, lid 455** (over 405 → 455 and 425 → 465).
**Verified (Hevy):** W3 (Oct 12) 415×3 @7, over the 405 ceiling. By `axial-floor-range-ceiling`, that
forfeits the W4 rung, and so does the missing check: no back check logged since Oct 2. Saturday's review
read it as "W4 stays 405". The app note on W4-D1 said "no check logged → repeat last week's floor", i.e. 385.
Pre-injury norm: 455×3 @7.5–8 and 465×3 @7.5 (Jul 2026), 480×2 @8 (Jun 22); best e1RM 517 (Oct 2025).
415×3 @7 ≈ 496 e1RM (RPE table), so an @8 triple is ~425–435. The ladder was reading him low.
**Root cause:** the ladder had become a dead letter. Its gate was a back check he stopped logging, and its
ceiling sat under what he was lifting @7. Holding him to it would cost a rung on paper, not on the bar.
**Actions taken:** W4-D1 squat 415×3 @8 floor, lid 455, backoffs 345×4 ×3, gates removed from the note;
pushed `--update --week 4 --start W4-D1` and read back from Hevy. `current-block.md` amended,
`active-issues.md` records that this is the athlete's call, not clinical clearance.
→ rules: `axial-return-ladder` (squat return closed), `axial-floor-range-ceiling` (no longer binds the squat)

### 2026-10-29 · general · block · accessories at 3 sets, lighter rest in light weeks · 2026-Q4-B06
**Feedback:** "Make sure that all the accessories have at least 3 sets. I see a lot of accessories put at 2
… Just increase to 3. Don't adjust the number of accessories per day." And: "For the deload and warm-up
week you can reduce the rest time. For primary I think it's 1 minute and 15 seconds. You can reduce to
1 minute."
**Verified (Hevy):** since the 10-12 change to 2 sets, he logged **3 working sets on 30 of 32 accessory
slots** in B6 W3–W5 (the two misses: W3-D3 Face Pull, W4-D4 Concentration Curl). The plan said 2. He was
doing 3. The prescription was the thing out of line. Primary rest is 75 s by tier (`rest_times.py`).
**Read as:** "warm-up week" = W1, the calibration/intro week. If he meant something else, re-scope.
**Root cause:** 2 sets was my lever for the B6 W1–W2 session length and accessory effort. The @8 stop did
the work; the set count he overrode himself from day one.
**Actions taken:**
- `scripts/hevy/rest_times.py`: `is_light_week()` (W1, or a `week_phases` label containing DELOAD; an
  explicit `"light"` on the phase wins) and `LIGHT_WEEK_REST_SECONDS` (primary 60 s). `push_block` passes
  the week through. Tests in `tests/test_rest_times.py`.
- B6 W5-D3 and W5-D4 (the two untrained sessions): every accessory to 3 sets at the same load, notes
  updated. Pushed `--update --start W5-D3`, read back from Hevy: 3 working sets on every accessory,
  primaries (dip, sumo) at 60 s.
- Not done: W5-D1/D2 are trained (he did 3 sets anyway). W1 is history.
→ rules: `accessory-effort-cap` (set floor 3), `whole-body-every-day` (dose wording), `hevy-rest-timers`
(light weeks)

### 2026-11-08 · exercise · general · weekend make-up is optional, so the calf raise goes in · 2026-Q4-B07
**Feedback:** "Let's not have the rule for the makeup workout because it's optional. Leave it up to me if I
don't want to do it but you still need to log it. Maybe with the dumbbell calf raise or something."
**Context:** W45 (B7 W1) make-up had only Bird Dog. Seated Calf Raise (Fri D4, 3 sets) was owed but
dropped as `never`: "the only home calf raise is standing, which is banned while the back is under
treatment". It showed up only in the record's "Owed, not made up" section, so to him it looked missed.
**Verified (Hevy):** W1-D4 (Nov 6) has no calf work. The rest of the week matched; Monday's pushdown, fly
and side plank were moved to Thu D3 and counted there.
**Read as:** the make-up is optional, so a restriction caution is his call there, not a reason to leave the
work out. The ban's actual reason is axial compression from a barbell or shoulder pad. One dumbbell in one
hand for a single-leg calf raise barely loads the spine. **The gym ban stands** (`equipment-fallbacks`):
no standing/barbell calf raise in the block itself.
**Actions taken:** `data/home-gym.json`, Seated Calf Raise `never` → home swap **Single Leg Standing Calf
Raise (Dumbbell)**, `standard`, load from the home log (25 lb default), 12 reps, note says it's optional.
Separate Hevy template from the gym's Seated Calf Raise, so a home load never anchors the machine.
Not extended to the other `never` entries (leg extension, leg curl, hip thrust, BSS: weekend lower body
before Monday's squat; landmine; lat pulldown). Those exclusions are about the program, not his back.
Asked whether he wants them in too.
→ rules: `weekend-makeup` (home equipment bullet)

### 2026-11-08 · general · weekend make-up leaves nothing out · 2026-Q4-B07
**Feedback:** "Please do not keep them out. Do not keep any workout out if they are missed. Just try to find
the alternative workout that I can do at home. If not please bring the workout as it is. Maybe I can be a
little bit more creative and do a similar alternative exercise at home. Once it's logged maybe you can see
what alternative I can do at home."
**Context:** right after the calf-raise entry above. I'd recommended keeping six `never` swaps out (leg
extension, leg curl, hip thrust and BSS for Monday's squat; landmine; lat pulldown). Overruled. Nothing was
owed from them this week, so this is a policy change, not a W1 fix.
**Read as:** applies to everything, Big-5 and barbell secondaries included, and the 5-exercise cap too
(a cap is also leaving work out). Kept: one set short is still ignored (his 10-17 rule), nothing in a
deload week, and the Saturday-only tag for work that pre-tires Monday.
**Actions taken:**
- `scripts/review/weekend_makeup.py`: no `never` class, no tier exclusion, no cap. An owed exercise
  with no swap, or `as_written: true`, goes in as the block's own sets set by set (top set and
  back-offs, gym loads, not snapped to the dumbbell rack), with a note to log what he actually did.
  Big-5/secondaries as written are Saturday only. Tests updated plus a set-by-set test (126 OK).
- `data/home-gym.json`: Lat Pulldown → Lat Pulldown (Band), wide pronated grip · Leg Extension → Sissy
  Squat (Weighted) · Hip Thrust → Single Leg Hip Thrust (Dumbbell) · BSS → BSS with dumbbells · Seated
  Leg Curl and Landmine Press → as written with ideas (sliding curl, angled half-kneeling DB press @7).
- Checked against B7 with a fully missed week simulated: 25 lines, payload builds.
→ rules: `weekend-makeup` (nothing owed is left out; dose; home equipment)

### 2026-11-08 · block · general · exercise · axial return from B8, a challenging moderate lift, and a weekly axial variant · 2026-Q4-B07 → B8+
**Feedback (verbatim, condensed):** "I agree B7 can be conservative for my lower back but from B8 we should
come back." · "In the future, maybe we should keep alternative blocks where one push hard on Squat and the
other one push hard on Sumo. But it does not mean that on Heavy Squat block, I want to have too conservative
on sumo, it should be somewhat challenging but in the level it is good for my lowerback." · "I think we
should have at least one alternative variant on D2 or D3. So if we have the heavy squat block, then D1 will
be heavy so we can have D2 or D3 Hinge variant. If we have the heavy sumo, we should have D2 or D3 squat
variant." · "We can have a little conservative pull up for awhile, and introduce the 'Hinge variant D2'."
**Context:** the coach had proposed (same day) putting the variant inside the support lift's own day as its
backoffs, to avoid a third axial day. **Athlete disagreed** and wants a separate variant session. Accepted —
it's a reasonable trade with the injection series ending (10-30 visit: 2–3 sites, "looked good"; next 11-27,
last ~December).
**Verified (record):** B6's moderate sumo ran **255–315** while B5/B4 sumo had reached 465–485; the gap is
what "too conservative" refers to. B7 W1 sumo 345×3 @7. Whole squat + hinge secondary pools are
`Blocked — medical` in `data/movement-library.csv`; paused squat was cut in B5 for being the second weekly
axial session — this feedback deliberately reverses that.
**Coach's position on placement:** **D2, in both block types.** D3 is always the day before D4 sumo — a
hinge variant there is two hinge days running, and a squat variant there is 24 h before a 405 pull (B7
banned exactly that). D2 costs a Mon→Tue axial pair instead, and in heavy-squat blocks shares the day with
the pull-up (CLAUDE.md: deadlift + pull-up never heavy together) — managed by pull-up first, pull-up
conservative (athlete's own call, both elbows), the variant at a fixed @7, and **straps** (right medial elbow
is the grip-flexor side). ❓ Placement pending athlete confirmation.
**Actions taken:** rules below. Library unblock of the chosen variants happens at B8 design. B7 unchanged.
→ rules: `alternating-axial-emphasis` (amended), `sumo-skill-lift` (moderate band floor), `axial-variant-weekly` (new)
**Addendum, same day (athlete answers):** doctor **heard the loads**; "come back" = **"normal heavy
lifting"**; the 10-30 shot was after the 6 am pull. **Norm = 455–485 on squat and sumo.** Hinge variant:
coach's pick, **barbell only** ("so it felt like a secondary movement and not accessories") → **Paused Sumo,
pause just above the knee.** Elbow pain is from the pull motion, not the grip → straps optional, not required.
D2 placement not contested; still ❓ until said.
→ rules: `sumo-back-cap` (re-opened from B9), `axial-variant-weekly` (barbell-only, B8 pick, straps optional)
**Addendum 2 (placement settled):** athlete: *"for the squat-heavy block, D2 will have the hinge variant. For
the sumo-heavy block, D3 will have the squat variant! … unless you have a strong pushback."* Coach: not a
strong pushback — the Mon/Thu squat spacing is a fair argument. Accepted with guardrails (D3 squat variant
@6.5, ≤3×3, ≤~70% of D1; a `tight` Saturday check moves it to D2). December shot ~12-18 (not booked; B8 W2
D4). No travel planned Dec 7 → Jan 8.
→ rules: `axial-variant-weekly` (placement)

### 2026-11-11 · general · exercise · supersets only on the same equipment · 2026-Q4-B07
**Feedback:** "If we have a machine workout, it cannot be a superset, because I can't hold a machine and work
on the other machine. If we want to have a superset, make sure it's the same equipment. If I have a dumbbell
fly and dumbbell lateral raise, for example, they can be a superset. If you have a chest fly machine and a leg
curl machine, I can't have a superset. If they are the same equipment, like two cable workouts, they can be a
superset."
**Verified (block JSON vs Hevy templates):** supersets were new in B7 (B5/B6 had none). **All six B7 pairs
broke it** — every one had a machine on at least one side: Pushdown (cable) ⚯ Chest Fly (machine) · Straight
Arm PD (cable) ⚯ Hip Thrust (Smith) · Seated Leg Curl (machine) ⚯ Lateral Raise (DB) · Lat Pulldown (cable) ⚯
Leg Extension (machine) · Reverse Pec Deck (machine) ⚯ Face Pull (cable) · Seated Calf Raise (machine) ⚯ CS
Incline Row (DB).
**Root cause:** the pairs were picked for muscle non-overlap and time, never for where in the gym each one is
done. Nothing in the design skill or the push asked.
**Actions taken:**
- `scripts/hevy/push_block.py`: `check_supersets` refuses a mixed-equipment or machine pair before the API is
  called. Cable counts as one station (Hevy labels cable "machine"; read from the title). Tests in
  `tests/test_push_block_supersets.py`. The old B7 JSON fails it on all six pairs, as it should.
- B7 amended **from W2-D3 (Thu 11-12) on**: all six pairs unpaired, notes cleaned, no load or exercise change.
  W2-D1/D2 are trained and left alone. The minutes the pairs saved go back on the clock; the named first cuts are unchanged.
→ rules: `superset-same-equipment` (new)

### 2026-11-11 · block · exercise · B7 barely rotated accessories · 2026-Q4-B07 → B8
**Feedback (question):** "How many accessories have we rotated? From the last block 6, I don't see many
changes on block 7, which makes the block a little bit less interesting."
**Verified (W2 of each block JSON):** B7 has 14 accessories; **12 are B6's, unchanged**. Out: Concentration
Curl (elbows), BSS (heavy-sumo block). In: Straight Arm Lat Pulldown (new), Hip Adduction (re-entry). **True
rotations (same target, new implement): zero.** Nine accessories have run since B5 or earlier (Pushdown, Leg
Curl, Lateral Raise, Hip Thrust, Lat Pulldown, Reverse Pec Deck, Face Pull, CS Incline Row, Seated Calf Raise).
B6 by comparison rotated ~4 off B5. He's right, and the rule's "change only a few" let me read it as "a few
at most" when it means "a few, every block".
**Actions taken:** `accessory-rotation` gets a floor of 3 real rotations per block, and drops/re-entries stop
counting. B7 left as is unless he asks for a W3 swap; B8 is where it's paid back.
→ rules: `accessory-rotation` (rotation floor)

### 2026-11-11 · block · exercise · rotation floor is 4, one per day; two B7 swaps from W3 · 2026-Q4-B07
**Feedback:** "Let's make it at least 4 rotations so I can see at least 1 accessory is rotated for each training
day (day 1 to 4)." · "Yes, swap those two lifts from W3 and get two legal pairs back."
**Verified (Hevy log):** Cable Fly Crossovers: 20 sessions, median 20/side, last 23×12 on 10-19. Lateral Raise
(Cable): 38 sessions, median 15×12. The block's written alternatives ("Seated Cable Fly 70", "Cable Lateral
Raise 20") were wrong. One was not in the log under that name and the other was 5 lb heavy. Corrected from the log.
**Actions taken:**
- `accessory-rotation`: floor 4, ≥1 per day; design skill prints a rotation table.
- B7 from W3-D1: Chest Fly (Machine) → **Cable Fly Crossovers** 20 ×12 (W5 15) ⚯ Tricep Pushdown. Lateral
  Raise (Dumbbell) → **Lateral Raise (Cable)** 15 ×12/arm (W5 10) ⚯ Straight Arm Pulldown, moved up beside
  it. Both cable + cable, one station. D2 first cut moves to the Landmine Press. W2 untouched.
→ rules: `accessory-rotation` (floor 4, one per day)
**Addendum (same day, athlete: "yes, build the rotation check"):** `scripts/review/rotation_check.py` +
`tests/test_rotation_check.py`. It reads the new block against the whole prior block (bridges skipped), pairs
each dropped accessory with a new one by Hevy primary muscle group (same day first), and fails under 4 rotations
or with a day at zero. Wired into `push_block`: a fresh full `--apply` refuses on failure; `--update`/`--start`
corrections aren't affected. Ran against history: **B6 vs B5 = 2** (DB Shoulder Press → Landmine, Leg Press →
Leg Extension). My earlier "~4" was wrong. **B7 W1 = 0, B7 W3 = 2** (D3/D4 still at zero).

### 2026-11-21 · general · Hevy folders, one per week · 2026-Q4-B08 →
**Feedback:** "Going forward, when you are creating the routines, can you make the separate folders for the
new block by the weeks? … E.g. 2026-Q4-B07-W1. I don't need to change for this block … apply the logic in the
next one, block 8, and so on."
**Verified (Hevy, today):** three folders — `2026-Q4-B07` (one folder, the whole block), `Weekend Make-up`, and
a mobility plan. B7's W1–W3 routines are gone from the app (deleted by hand once trained); W4/W5 remain. Two B6
leftovers (`W5-D3 Dip + Upper Back`, `W5-D4 Sumo (moderate) + Spoto`) and a bridge routine still sit loose.
**Root cause:** `push_block` hard-coded one folder titled with the block id. There was no layout option.
**Found on the way:** the routine lookup that decides skip-vs-overwrite matched by title across the **whole
account**. Titles carry no block id, and B3/B4 both had `W1-D1 Squat + Comp Bench`. A B8 that repeats a B7
day label would have had its W1-D1 skipped, or with `--update`, written over the B7 leftover. It hasn't bitten
yet only because the labels changed every block and he deletes trained routines.
**Actions taken:**
- `scripts/hevy/push_block.py`: `folder_layout` (spec key; `"per-week"` default, `"single"` legacy),
  `folder_title` → `<block-id>-W<n>`, `resolve_folder` (reuse-before-create per week; never creates in
  `--update`). Folders are made in ascending week order and only for the weeks being pushed, so a
  `--start W3-D2` can't leave empty W1/W2 folders behind. `existing_routines` is now scoped to the block's own
  folders, falling back to the whole account only when an update can't find them.
- `brain/current-block.json` (B7) pinned `"folder_layout": "single"`: its next `--update` is unchanged.
  Archives untouched — they're never pushed again.
- Tests in `tests/test_push_block_folders.py` (150 pass). Dry-run of a per-week copy of the spec from W3-D1
  prints W3, W4, W5 folders, in order.
- `designing-training-block` and `amending-live-block` skills updated.
→ rules: `hevy-folder-per-week` (new)

### 2026-12-04 · general · back checks by exception · 2026-Q4-B08 →
**Feedback:** "you don't have to ask about the back condition anymore unless you feel like it for the next
couple of weeks or months, but I think it's unnecessary." Same day: the 11-27 shot was given, the back is
*"almost healed (90%)"*, the 12-18 shot is the last one.
**Verified:** `brain/back-checks.md` — the last row is 2026-11-06. B7 logged **2 checks in 9 axial sessions**,
so the "no word = repeat the load" gate was mostly holding on paper.
**Coach's position:** agreed, with one condition: the gate moves to the log, where it runs without him. A
lift's next step needs **no report of `tight`/`sore` AND a logged top set at or under its RPE cap**. Silence
reads as fine; a reported `tight` holds; two `sore` still stops axial work. Daily checks come back on any
`sore`, hard-stop symptom or clinician restriction.
**Actions taken:**
- `scripts/review/back_checks.py`: `BY_EXCEPTION_FROM = "2026-12-04"`; from that date an unreported axial
  session is `silent` = fine, not missing. Test added.
- `scripts/review/narrate.py`: the weekly review no longer asks for checks or lists missing ones; it mentions
  the back only for a reported `tight`/`sore` or a tripped escalation.
- B8 draft: the "one word Tuesday morning" lines and the "no check -> repeat" sumo gate rewritten.
→ rules: `back-check-by-exception` (new)

### 2026-12-04 · general · next-block draft before the weekend · 2026-Q4-B08 →
**Feedback:** "Could we do it maybe at 8 pm Friday if week 4 ends on Friday as scheduled? … If the last training
of week 4 hasn't happened for Friday, maybe wait until Saturday, and Saturday at 8 pm … generated at the most. I
don't think I'm going to go to training Sunday … If you generate Sunday at 12:39, then I don't have much time to
review because I'm probably going to review it over the weekends and not on weekdays."
**Actions taken:**
- `draft_next_block check`: the guard proceeds on the W4 **Friday** only once that week's last prescribed
  session is in the log, and on the W4 **Saturday** regardless (the deadline). Never redrafts over a current
  draft. Catch-up on any later firing while the draft is missing or stale.
- `sync-hevy-log.yml`: an extra Fri + Sat late-afternoon sync, so the Friday session is in the repo before the
  8 pm draft (the nightly sync lands after midnight).
- The scheduled cloud task moved from Sun 12:39 to **Fri + Sat 19:47 Toronto**.
→ rules: `draft-before-the-weekend` (new)

### 2026-12-04 · general · block review on the same schedule as the draft · 2026-Q4-B08 →
**Feedback:** "Shouldn't the current block review also be generated on schedule? I think we should do that at the
same time as, exactly the same as, when we are drafting the next block, right? Is it not scheduled?"
**Verified:** not scheduled. Draft mode explicitly skipped the review gate and left the retrospective to a manual
step after W5. B6's review was written late; B7's is still unwritten as of today.
**Coach's position:** agreed, and ordered: the review runs **first** in the same session, the draft is designed
from it. W5 is a deload, so W1–W4 is the review that matters; W5 is a short addendum at finalization.
**Actions taken:**
- `reviewing-block`: new *Provisional mode* (W1–W4, PROVISIONAL REVIEW banner, no Sheet credentials needed).
- `designing-training-block` draft mode: Step 0 now runs the provisional review instead of skipping it.
- Routine prompt + scheduled task: review → draft → one PR with both.
- `handover.py` reports a provisional review as written-for-W1–W4; `notify` links it in the Telegram heads-up.
→ rules: `review-with-draft` (new)

### 2026-12-05 · general · "two sore = stop" replaced by a step-down · 2026-Q4-B08 →
**Feedback:** "I don't recall I set the rule like this. Also, two sore in a row shouldn't stop the squats and
deadlift. I believe that's not good. Maybe we have to wait for four or more in a row, then might have to suggest
stopping it." Then, on the coach's 3-vs-4 proposal: "go with 3, rewrite the rule."
**Verified:** he's right that he didn't set it. It was written by the coach on **2026-08-07** (`brain/memory.md`)
as a hard escalation trigger attached to his decision to keep training against the doctor's "stop heavy
lifting", mid-injection-series, and copied forward since. That context is over.
**Coach's position:** four is too long (~1.5 weeks of heavy axial on a back reporting its worst word); stopping
at two is too blunt now. Step down instead, stop at three. Symptom hard stops stay immediate.
**Actions taken:**
- `scripts/review/back_checks.py` `escalation()`: returns the current sore `streak`, `step`
  (skip-top / backoff / stop) and the `action`; `tripped` only at 3. A silent session after 2026-12-04 reads
  fine and ends a run (bug caught while checking: it didn't, at first). `render` + `narrate.py` state the step.
- Rules (`axial-return-ladder`, `back-check-by-exception`, `sumo-back-cap`), `active-issues.md` and the B8 draft
  notes rewritten. No tests added, at the athlete's call.
→ rules: `sore-step-down` (new)


### 2026-12-05 · load + general · App shows the lid, loads go on a bar, notes in bullets, secondaries warm up · 2026-Q4-B08 →
**Feedback (three items):**
1. *Loads.* "I know we are setting the floor value … Make sure the value is something that I can put the weight
   on, like there's only 45 lbs., 25 lbs., 10 lbs., 5 lbs., 2.5 lbs. … don't put … 137.5." First ask: a value
   between floor and lid, on the higher side, "so I can aim for the north. Otherwise … I need to target the
   floor." Then, his final call: "instead of putting the floor value, let's put the ceiling value as a default.
   If I don't feel like the condition is … good, then I can always look at the notes and adjust it to lower the
   load. Let's do that, actually."
2. *Notes.* "Sometimes it's not quite easy to read … summarize it with bullet points … especially with the
   primary lift … quite multi-line notes."
3. *Warm-ups.* "Even for the secondary lift, such as the bench variant, let's put the warm-up sets as well."
**Verified:**
- Under `axial-floor-range-ceiling` the app's top set was the **floor** on every ranged lift (B8: squat W1/W2/W4,
  D1 bench W1–W4, W2 dip), and he trains off the app number. So the floor became the target.
- Plate-loadability: B7 and the B8 draft already pass, so nothing was un-loadable yet. Nothing enforced it,
  though: `push_block` snapped to 0.5 lb, which lets a 137.5 squat through.
- Warm-ups: `warmups.py` only touched `primary`. Every B7 Spoto (5/5) and every B8 Paused Sumo and 3ct Pause
  Bench shipped with zero warm-up sets.
**Coach's position:** the lid as the app number is fine, and arguably better, because his four-block pattern is
running *past* the number in the app. Putting the lid there makes the app number the hard line. Two things stay:
the week's RPE still stops the climb under the lid, and backoffs stay keyed off the floor.
**Actions taken:**
- `scripts/hevy/load_checks.py` (new): barbell loads in 5 lb steps from a 45 bar, belt loads in 2.5 lb steps
  (BW warm-up exempt), primaries and secondaries. A ranged top set must equal the lid in `display_load`.
  `push_block` prints the problems and **refuses `--apply`** on any.
- `push_block._notes_with_scheme`: multi-line notes get the `[sets×reps]` scheme on its own line.
- `warmups.py`: secondaries (barbell variants) get the same ramp as primaries.
- B8 draft: ranged top sets moved to the lid, every primary/secondary note rewritten as bullets (floor on a
  "Bad day" line), warm-ups regenerated (Paused Sumo, 3ct Pause Bench, ramps under the new lids). Tests: 179 pass.
→ rules: `top-set-at-the-lid` (new; amends `axial-floor-range-ceiling`), `plate-loadable` (new),
`notes-as-bullets` (new), `primary-warmup-ramp` (extended to secondaries)

### 2026-12-05 · block + exercise · Real rotations, core rotates half, "try a new" every block · 2026-Q4-B08 →
**Feedback:** after the coach's own B8 audit (accessories mostly carried over, two of the four
"rotations" a handle change, core identical B5 → B8): "I don't have Ab Wheel. But going forward, let's
rotate half of the core exercises. We have a 4-day training, so I want the two of them rotated for core
exercises. Also, for the accessories … let's make sure we are rotating at least four of them. I mentioned
it to you: I want to target the muscles that I can't target in the previous blocks. Going forward, always
something like 'try a new' and maybe target the muscle that I haven't touched on for a while. I trusted
you, but you didn't capture it. Can you make sure that's captured?"
**Verified:** he did say it, and it *was* written down: `accessory-rotation` has required "1–2 genuinely
new accessory/secondary movements that expand an under-trained muscle group" since 2026-06-18. It was
never checked. `rotation_check` only counted name changes per muscle, so B8 passed with Rope Pushdown for
Pushdown and a cable reverse fly for the pec deck, and its "expansion" was a re-entry (Hip Abduction) the
draft itself admitted wasn't new. Core: Side Plank 3×40s, Pallof 20 lb, Dead Bug 3×10, Bird Dog 3×10 in
B5, B6, B7 and B8, never rotated, never progressed. Meanwhile the log has Side Plank at 70–76 s.
Neglected muscles, last 180 days (Hevy log, working sets): forearms 0, neck 0, **traps 3**, abductors 5,
adductors 34, calves 39.
**Root cause:** a rule with no check. The coach treated "rotation check ✅" as done.
**Actions taken:**
- `rotation_check`: cosmetic swaps (same movement after implement/handle words are stripped) are reported
  and not counted; ≥2 core rotations required; ≥1 new movement for a neglected muscle (<20 sets in the
  180 days before the block) required, and the neglected groups are printed from the log.
- B8 regenerated on the accessory and core slate (see `brain/next-block-draft.md`, rotation table).
→ rules: `accessory-rotation` (tightened: cosmetic swaps, try-a-new enforced), `core-rotation` (new)

### 2026-12-05 · general · The review lands at noon on its own, and opens with a summary · 2026-Q4-B08 →
**Feedback:** "Can we also add a scheduled task to generate the reviews as soon as the last training of
week 4 is done, around Friday noon of week 4 … so I can take a look at it before looking at the draft at
night?" And: "I also want to have a good summary of what the block review was, mainly around: what is
something that I need to improve, what I did well, what I need to continue on. Maybe have bullet points,
and maybe you can have some questions and anything you want to mention."
**Verified:** the review and the draft were one evening job (`review-with-draft`, Fri/Sat 19:47), so the
review only ever arrived alongside the draft it had already shaped. No review has had a summary: B7's
verdict is a paragraph, and the useful parts are spread across four sections.
**Actions taken:**
- New scheduled task **"End-of-W4 block review"**, Fri + Sat 11:42 Toronto, prompt
  `scripts/review/review_block.prompt.md`. `draft_next_block check --for review` is the guard (same
  W4 calendar; done once `reviews/<id>.md` exists). The session syncs Hevy itself, writes the review,
  opens a `(end-of-W4 review)` PR and dispatches the new `review-ready` Action **once** for the Telegram
  (dispatch, not push, so no repeat copies).
- The evening draft prompt merges that branch and designs from it, writing a review only as a fallback.
- `scripts/review/review_notify.py` (new): `--check` validates the five-part summary; default sends it.
- `reviewing-block` skill: the Summary is the review's first section. B7's review got one retroactively.
→ rules: `review-before-the-draft` (new; amends `review-with-draft`), `review-summary` (new)

### 2026-12-06 · general · Teach me: the coach's thinking, a multi-block projection, one line for me · 2026-Q4-B08 →
**Feedback** (asked during the nine-month self-reflection, "which of these are true since switching?"):
"Actually yeah, I want to learn more and I didn't find it. Maybe when you're drafting the new blocks or
providing me with a weekly or block-wise review, share what you thought as an elite powerlifting coach.
I need your input, right? … In terms of costing time, actually you're saving tons of my time, so this is
great. That you have a scheduled job for generating these reviews, drafting the next block, and pushing
the routines into the Hevy app does save tons of my work, so keep doing it. For the trust and motivation,
I think it'll come down to the first point: I want to learn more. I want the rationale behind why you're
choosing the load that way for the blocks, what we are aiming for in the next 2, 3 blocks, and how we are
projecting it. It may be one line of motivation, a phrase based on my circumstances, on my progress, or on
my mistake. That would really help."
**Verified against the record:** B6's and B7's reviews spend most of their words on cap breaches and gates.
The `review-summary` parts are all backward-looking. The only multi-block plan is the 2026-11-08 axial
roadmap in `brain/memory.md`: axial lifts only, no numbers for bench, pull-up or dip, no projection against
the goals, never graded. The quarterly and yearly goal-pacing reviews in `reference/how-this-works.md`
never ran. The block files do carry some load rationale (B8's "why floor-and-lid"), but nothing that
projects forward or explains the program's principles.
**Root cause:** the review format was built to catch misses (each incident added a check), and nothing
asked it to teach or to look forward. Same family as 2026-12-05: a wish with no check doesn't hold.
**Actions taken:**
- `reviews/retro-2026-B01-B07.md`: the first self-reflection, a goal-pacing review against the human-coach
  era, and "Coach's thinking: the program in six ideas".
- `brain/roadmap.md` (new): the B8 → B11 projection per lift against the April 2027 targets, how it's built,
  and a projected-vs-actual table that every block review fills in.
- `review_notify`: the summary gains a sixth part, **🎯 Where this is going**, which `--check` requires and
  the Telegram carries. A review must also have a `## Coach's thinking` section.
- `reviewing-block` and `designing-training-block` skills, both routine prompts (repo copy and scheduled
  task), and the weekly narrator (`narrate.py`) are all updated to match.
- Automation stays exactly as it is (his call: it saves him time).
→ rules: `coach-thinking` (new), `review-summary` (sixth part)

### 2026-12-13 · exercise + general · The home make-up put cable and machine exercises in my living room · 2026-Q4-B08 →
**Feedback:** "Why is the weekly routine has the trainings with the machine and cables... I thought you know that I only
have the limitted equipment.. NO???"
**Verified against the record:** `Make-up · W1 · Dec 12–13` (pushed 2026-12-13 08:08 EST) listed Triceps
Kickback (Cable), Cable Fly Crossovers and Hip Abduction (Machine). His home equipment was on file
(`data/home-gym.json`: dumbbells 5–50, bench, bands), but its swap table was B7's. B8 brought in 13
accessory/core slots with no entry, and the job's fallback for "no swap" is the gym exercise as written.
The coach saw the gym names in the dry run before dispatching it, mentioned them and shipped anyway.
**Root cause:** nothing tied the swap table to the block. Designing B8 never asked "can he do this at
home?", and the as-written fallback made the gap silent. Same family as 2026-12-05: a wish with no check
doesn't hold.
**Actions taken:**
- `data/home-gym.json`: home swaps for all 13 B8 slots (cable kickback → DB kickback, cable fly → DB fly on
  the floor, straight-arm pulldown → band, cable lateral → DB lateral, lying leg curl → Nordic 3×5 Saturday
  only, hip abduction → band clamshell, V-row → chest-supported DB row, the DB/bodyweight ones as
  themselves). The Pallof note now says the cable name is Hevy's, the band is his.
- The W50 routine overwritten in place with the home versions; `reviews/makeup/2026-W50.md` corrected.
- `tests/test_weekend_makeup.py`: every D1–D4 accessory/core in the running block must have a home entry,
  and every home swap must sit on dumbbell, band or bodyweight equipment (two named exceptions where Hevy
  only has a gym title).
- `designing-training-block` and `amending-live-block` skills: a home entry for every accessory/core slot.
→ rules: `weekend-makeup` (home entry per slot)
