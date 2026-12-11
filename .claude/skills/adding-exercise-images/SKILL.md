---
name: adding-exercise-images
description: Give a custom Hevy exercise a picture — find a matching illustration (gray figure, target muscles in red, the style of Hevy's own thumbnails), export it as a square JPEG and hand it over for attaching in the app; optionally create the custom exercise in Hevy first. Triggers on "add a picture/image to <exercise>", "my custom exercises have no image", "create a new exercise/movement in Hevy", or a new custom movement entering a routine.
---

# Adding exercise images

Hevy's stock exercises ship with an illustration; custom ones ship with a blank. A blank
tile in a routine is harder to scan at 6am, and the athlete wants every movement pictured
— an exact match if one exists, a close relative if not, but never empty.

Tool: `scripts/hevy/exercise_images.py`. Record: `data/exercise-images.json`.

## The limit you work inside

**Hevy's public API cannot attach an image.** It can read and create exercise templates,
nothing more — `OPTIONS /v1/exercise_templates/{id}` answers `Allow: GET,HEAD` (probed
2026-12-08). So this procedure ends with the JPEG on his phone; he sets it in the app
(the exercise → edit → image). Never say an image is attached until he says it is.

## Never

- **Never commit the images.** They're ExerciseDB's art; `out/` is gitignored. Commit the
  *choice* (`data/exercise-images.json`), not the file.
- **Never create a custom exercise without his yes.** `create` is a dry run until `--apply`,
  and it refuses a title that already exists (stock or custom) — a duplicate splits his
  history across two templates, the same failure `exercise-name-mapping` guards against.
- **Never pick a motion-blurred frame.** The GIFs cross-fade between key poses; in a
  12-frame GIF only f0 and f6 are clean. Look at the frames before choosing.
- **Never route around a blocked image site.** Fitwill (`fitwill.app`) and ExerciseDB's
  `v1.` host sit behind bot checks; that is a no, not a puzzle.

## Procedure

### 1. Find what's missing

```
python -m scripts.hevy.exercise_images missing --folder "<folder title or part of it>"
```

Lists custom exercises with no picture and whether each is already mapped. Stock
exercises always have their own picture and are never listed.

### 2. (New movement only) create it in Hevy

```
python -m scripts.hevy.exercise_images create "<Title>" --type duration --muscle adductors [--equipment none] [--other hamstrings]
```

Read the dry run back to him (title, type, primary muscle), then re-run with `--apply`.
Types: `duration` for holds, `reps_only` for bodyweight drills, `weight_reps` if he loads
it. Check first that Hevy doesn't already stock the movement under another name — a stock
exercise brings its own picture and needs none of this.

### 3. Find candidates and look at them

```
python -m scripts.hevy.exercise_images candidates "<Hevy title>"
python -m scripts.hevy.exercise_images frames <exerciseId>
```

`candidates` ranks the ExerciseDB catalog (cached 30 days in `out/.cache/`) and writes a
contact sheet of first + middle frames to `out/exercise-images/_review/`. **Read the PNG**;
names lie, pictures don't. `frames` shows every frame of one candidate to choose the held
position. If a mobility name finds nothing, widen `SYNONYMS` in the script (the library
calls a couch stretch a "hip flexor and quad stretch", a pike a "spine stretch").

Grade the pick honestly:
- **exact** — the same movement.
- **close** — the same shape with a different prop or entry (runner's stretch for a half split).
- **proxy** — the library has no picture of it; the nearest one that loads the same tissue
  (a chest-and-front-delt opener for reverse prayer). He accepts a proxy over a blank.

### 4. Record, export, check, hand over

Add the entry to `data/exercise-images.json` (Hevy title + template id, ExerciseDB id +
name, frame, match, a one-line note, `"attached": false`), then:

```
python -m scripts.hevy.exercise_images export --title "<Hevy title>"
```

It writes `out/exercise-images/<slug>.jpg`: the frame, trimmed to the figure and squared
at 600 px (Hevy's own profile-image size). **Look at it** before sending: trimmed, crisp,
red where the stretch is. Send the files with SendUserFile, named by exercise, and say
which ones are proxies.

### 5. Close it out

When he confirms they're on, set `"attached": true` for those entries and commit the
mapping with a one-line message. `missing` will stop listing them on its own: Hevy
reports a `thumbnail_url` once a picture is set.

## Network

The cloud environment must allow `api.hevyapp.com`, `oss.exercisedb.dev` (the free v1
API: catalog and search) and `static.exercisedb.dev` (the GIFs). On a proxy 403, propose
the host through the environment tools; don't work around it. Some catalog rows point at
GIFs that are gone (404); `candidates` skips them, and a same-named twin is often live.
