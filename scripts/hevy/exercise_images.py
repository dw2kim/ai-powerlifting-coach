"""Pictures for custom Hevy exercises.

Hevy's stock exercises come with an illustration (gray anatomical figure, the working
muscles in red). Custom exercises come with nothing. This finds a matching illustration
for one and exports it as a square JPEG ready to attach in the app.

**The attach step is manual.** Hevy's public API can read exercise templates and create
them, but it has no route to edit one or upload an image (`OPTIONS /exercise_templates/{id}`
answers `Allow: GET,HEAD`; probed 2026-12-08). So this tool gets the picture as far as
your phone; the last tap is yours: Hevy → the exercise → edit → image.

Image source: the free ExerciseDB v1 API (`oss.exercisedb.dev`, GIFs on
`static.exercisedb.dev`) — no key, ~1,500 exercises, same illustration style as Hevy's
own thumbnails (it is the library the athlete's hand-picked Frog Stretch came from).
Both hosts must be on the cloud environment's network allowlist.

Which picture goes on which exercise is a judgment call, so it's recorded in
`data/exercise-images.json` (Hevy title → ExerciseDB id + frame). The images themselves are
third-party and are never committed: they go to `out/exercise-images/` (gitignored).

    # which custom exercises in a routine folder still have no picture
    python -m scripts.hevy.exercise_images missing --folder "Flexibility"

    # ranked candidates for a name, plus a contact sheet of key frames to look at
    python -m scripts.hevy.exercise_images candidates "couch stretch"

    # every frame of one candidate, to choose the held position
    python -m scripts.hevy.exercise_images frames qBcKorM

    # export every mapped exercise (or one, with --title) to out/exercise-images/
    python -m scripts.hevy.exercise_images export [--title "Couch Stretch"]

    # create a new custom exercise in Hevy (dry run unless --apply)
    python -m scripts.hevy.exercise_images create "Pancake Stretch" --type duration \\
        --muscle adductors [--equipment none] [--other hamstrings] [--apply]
"""
from __future__ import annotations

import argparse
import difflib
import io
import json
import re
import sys
import time
from pathlib import Path

import requests

REPO = Path(__file__).resolve().parents[2]
MAPPING_PATH = REPO / "data" / "exercise-images.json"
OUT_DIR = REPO / "out" / "exercise-images"
CACHE_PATH = REPO / "out" / ".cache" / "exercisedb_catalog.json"
CACHE_MAX_AGE_S = 30 * 24 * 3600

EXERCISEDB_API = "https://oss.exercisedb.dev/api/v1/exercises"
EXPORT_PX = 600  # Hevy stores profile images as 600 px squares ("600kg-…" in the S3 key)

# Hevy's create-exercise enums (from the API's own validation error, 2026-12-08).
HEVY_MUSCLES = (
    "abdominals shoulders biceps triceps forearms quadriceps hamstrings calves glutes "
    "abductors adductors lats upper_back traps lower_back chest cardio neck full_body other"
).split()
HEVY_TYPES = (
    "weight_reps reps_only bodyweight_reps bodyweight_assisted_reps duration "
    "weight_duration distance_duration short_distance_weight"
).split()
HEVY_EQUIPMENT = "none barbell dumbbell kettlebell machine plate resistance_band suspension other".split()

STOPWORDS = {"the", "a", "an", "of", "with", "and", "to", "on", "in", "hold", "progression"}

# Mobility names rarely match a strength library word for word. Each entry widens a query
# term to what ExerciseDB actually calls that shape. Extend it when a search comes up empty.
SYNONYMS: dict[str, list[str]] = {
    "fold": ["toe", "touch"],
    "forward": ["toe", "touch"],
    "pike": ["spine", "seated", "hamstring"],
    "split": ["straddle", "wide", "angle", "lunge", "runners"],
    "middle": ["wide", "angle", "straddle", "adductor"],
    "couch": ["hip", "flexor", "quad", "squad"],
    "wheel": ["bridge", "decline"],
    "backbend": ["bridge", "upward", "dog"],
    "prayer": ["chest", "shoulder", "pec"],
    "towel": ["triceps", "overhead"],
    "flexion": ["lat", "pec", "wall"],
    "jefferson": ["toe", "touch", "spine", "circular"],
    "frog": ["frog", "butterfly"],
    "cossack": ["lateral", "lunge", "side"],
}


# ---------------------------------------------------------------- pure helpers (tested)

def slugify(title: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return s or "exercise"


def tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOPWORDS]


def expand(query: str) -> set[str]:
    out = set(tokens(query))
    for t in list(out):
        out.update(SYNONYMS.get(t, []))
        if t.endswith("s"):
            out.add(t[:-1])
    return out


def score(query: str, name: str) -> float:
    """How well an ExerciseDB name matches a Hevy exercise title. Literal token hits
    count double, synonym hits once, plus a little string similarity to break ties.
    Stretches get a nudge — for a mobility movement the stretch version is the right
    picture far more often than the loaded strength exercise of the same name."""
    q_lit, q_all = set(tokens(query)), expand(query)
    n_toks = set(tokens(name))
    n_toks |= {t[:-1] for t in n_toks if t.endswith("s")}
    lit = len(q_lit & n_toks)
    syn = len((q_all - q_lit) & n_toks)
    sim = difflib.SequenceMatcher(None, query.lower(), name.lower()).ratio()
    bonus = 0.5 if re.search(r"stretch|pose|yoga", name, re.I) else 0.0
    return 2.0 * lit + 1.0 * syn + sim + (bonus if lit + syn else 0.0)


def rank(query: str, catalog: list[dict], n: int = 9) -> list[tuple[float, dict]]:
    scored = [(score(query, e["name"]), e) for e in catalog]
    scored = [(s, e) for s, e in scored if s >= 1.0]
    scored.sort(key=lambda se: (-se[0], se[1]["name"].lower()))
    return scored[:n]


def missing_images(templates: list[dict]) -> list[dict]:
    """Custom templates with no picture. Stock exercises always ship with one."""
    return [t for t in templates if t.get("is_custom") and not t.get("thumbnail_url")]


def content_box(img, threshold: int = 235, margin: float = 0.08) -> tuple[int, int, int, int]:
    """Bounding box of the figure (anything darker than near-white), padded by margin of
    its larger side and clamped to the image. Whole image if it is blank."""
    gray = img.convert("L").point(lambda v: 255 if v < threshold else 0)
    box = gray.getbbox()
    if not box:
        return (0, 0, img.width, img.height)
    l, t, r, b = box
    pad = int(max(r - l, b - t) * margin)
    return (max(l - pad, 0), max(t - pad, 0), min(r + pad, img.width), min(b + pad, img.height))


def frame_image(gif_bytes: bytes, frame: int, px: int = EXPORT_PX, trim: bool = True):
    """One frame of a GIF as a square RGB image on white, scaled to px. trim crops to the
    figure first, so it fills the thumbnail the way Hevy's stock pictures do — the app
    shows these small, and a figure in a sea of white reads as a smudge."""
    from PIL import Image

    im = Image.open(io.BytesIO(gif_bytes))
    n = getattr(im, "n_frames", 1)
    if not 0 <= frame < n:
        raise ValueError(f"frame {frame} out of range (GIF has {n} frames: 0–{n - 1})")
    im.seek(frame)
    flat = Image.new("RGB", im.size, "white")
    rgba = im.convert("RGBA")
    flat.paste(rgba, (0, 0), rgba)
    if trim:
        flat = flat.crop(content_box(flat))
    side = max(flat.size)
    canvas = Image.new("RGB", (side, side), "white")
    canvas.paste(flat, ((side - flat.width) // 2, (side - flat.height) // 2))
    return canvas.resize((px, px), Image.LANCZOS)


def build_create_payload(title: str, ex_type: str, muscle: str, equipment: str = "none",
                         other: list[str] | None = None) -> dict:
    errs = []
    if ex_type not in HEVY_TYPES:
        errs.append(f"--type must be one of {HEVY_TYPES}")
    if muscle not in HEVY_MUSCLES:
        errs.append(f"--muscle must be one of {HEVY_MUSCLES}")
    if equipment not in HEVY_EQUIPMENT:
        errs.append(f"--equipment must be one of {HEVY_EQUIPMENT}")
    bad_other = [m for m in (other or []) if m not in HEVY_MUSCLES]
    if bad_other:
        errs.append(f"--other has unknown muscles {bad_other}")
    if not title.strip():
        errs.append("title is empty")
    if errs:
        raise ValueError("; ".join(errs))
    return {"exercise": {
        "title": title.strip(),
        "exercise_type": ex_type,
        "equipment_category": equipment,
        "muscle_group": muscle,
        "other_muscles": list(other or []),
    }}


# ---------------------------------------------------------------- I/O

def load_mapping() -> dict:
    return json.loads(MAPPING_PATH.read_text())


def load_catalog(refresh: bool = False) -> list[dict]:
    """The whole ExerciseDB v1 catalog (~1,500 rows, metadata only), cached for 30 days."""
    if not refresh and CACHE_PATH.exists() and time.time() - CACHE_PATH.stat().st_mtime < CACHE_MAX_AGE_S:
        return json.loads(CACHE_PATH.read_text())
    out, after = [], None
    while True:
        params = {"limit": 100, **({"after": after} if after else {})}
        r = requests.get(EXERCISEDB_API, params=params, timeout=30)
        if r.status_code == 429:
            time.sleep(5)
            continue
        r.raise_for_status()
        body = r.json()
        out += body["data"]
        if not body["meta"].get("hasNextPage"):
            break
        after = body["meta"]["nextCursor"]
        time.sleep(0.3)
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    CACHE_PATH.write_text(json.dumps(out))
    return out


def fetch_gif(exercisedb_id: str, catalog: list[dict] | None = None) -> bytes:
    url = f"https://static.exercisedb.dev/media/{exercisedb_id}.gif"
    for e in catalog or []:
        if e["exerciseId"] == exercisedb_id:
            url = e["gifUrl"]
            break
    r = requests.get(url, timeout=30)
    if r.status_code == 404:
        raise FileNotFoundError(f"{exercisedb_id}: the catalog lists it but the GIF is gone ({url})")
    r.raise_for_status()
    return r.content


def contact_sheet(entries: list[tuple[str, bytes]], frames: str, path: Path) -> Path:
    """Tiles of (label, gif). frames='key' → first + middle frame; 'all' → every frame."""
    from PIL import Image, ImageDraw

    cell = 180 if frames == "key" else 120
    rows = []
    for label, gif in entries:
        n = getattr(Image.open(io.BytesIO(gif)), "n_frames", 1)
        idx = list(range(n)) if frames == "all" else sorted({0, n // 2})
        row = Image.new("RGB", (len(idx) * cell, cell + 32), "white")
        d = ImageDraw.Draw(row)
        for j, k in enumerate(idx):
            row.paste(frame_image(gif, k, cell), (j * cell, 0))
            d.text((j * cell + 2, cell + 2), f"f{k}", fill="black")
        d.text((2, cell + 16), f"{label}  ({n} frames)", fill="black")
        rows.append(row)
    cols = 3 if frames == "key" else 1
    w = max(r.width for r in rows)
    h = max(r.height for r in rows)
    sheet = Image.new("RGB", (cols * w, ((len(rows) + cols - 1) // cols) * h), "white")
    for i, r in enumerate(rows):
        sheet.paste(r, ((i % cols) * w, (i // cols) * h))
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
    return path


# ---------------------------------------------------------------- commands

def cmd_missing(args) -> int:
    from scripts.hevy.client import HevyClient

    c = HevyClient()
    mapping = {m["hevy_title"].lower(): m for m in load_mapping()["images"]}
    if args.folder:
        folders = [f for f in c.paginate("/routine_folders", "routine_folders")
                   if args.folder.lower() in f["title"].lower()]
        if not folders:
            print(f"no routine folder matches {args.folder!r}")
            return 1
        ids = {f["id"] for f in folders}
        tpl_ids = []
        for r in c.paginate("/routines", "routines"):
            if r.get("folder_id") in ids:
                tpl_ids += [e["exercise_template_id"] for e in r["exercises"]]
        templates = [c.get(f"/exercise_templates/{t}") for t in dict.fromkeys(tpl_ids)]
        print(f"folder(s): {', '.join(f['title'] for f in folders)}")
    else:
        templates = list(c.paginate("/exercise_templates", "exercise_templates", page_size=100))
    todo = missing_images(templates)
    print(f"{len(templates)} exercises, {len(todo)} custom with no picture\n")
    for t in todo:
        m = mapping.get(t["title"].lower())
        state = f"mapped → {m['exercisedb_id']} f{m['frame']}" if m else "UNMAPPED — run `candidates`"
        print(f"  {t['title']:<45} {t['primary_muscle_group']:<12} {state}")
    return 0


def cmd_candidates(args) -> int:
    catalog = load_catalog(args.refresh)
    hits = rank(args.query, catalog, args.n * 3)
    if not hits:
        print("no candidates — add a synonym to SYNONYMS or try another wording")
        return 1
    # The catalog lists some GIFs that no longer exist, often beside a live twin of the
    # same name — skip the dead ones and keep going until n live candidates are shown.
    entries = []
    for s, e in hits:
        try:
            gif = fetch_gif(e["exerciseId"], catalog)
        except FileNotFoundError:
            continue
        print(f"  {s:5.2f}  {e['exerciseId']}  {e['name']}  [{', '.join(e['targetMuscles'])}]")
        entries.append((f"{e['exerciseId']} {e['name'][:40]}", gif))
        if len(entries) == args.n:
            break
    if entries:
        path = contact_sheet(entries, "key", OUT_DIR / "_review" / f"candidates-{slugify(args.query)}.png")
        print(f"\ncontact sheet (first + middle frame): {path}")
    return 0


def cmd_frames(args) -> int:
    gif = fetch_gif(args.exercisedb_id, load_catalog())
    path = contact_sheet([(args.exercisedb_id, gif)], "all",
                         OUT_DIR / "_review" / f"frames-{args.exercisedb_id}.png")
    print(f"every frame: {path}")
    return 0


def cmd_export(args) -> int:
    entries = load_mapping()["images"]
    if args.title:
        entries = [m for m in entries if m["hevy_title"].lower() == args.title.lower()]
        if not entries:
            print(f"{args.title!r} is not in {MAPPING_PATH.relative_to(REPO)} — add it first")
            return 1
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    catalog = load_catalog()
    for m in entries:
        img = frame_image(fetch_gif(m["exercisedb_id"], catalog), m["frame"])
        path = OUT_DIR / f"{slugify(m['hevy_title'])}.jpg"
        img.save(path, "JPEG", quality=92)
        print(f"  {m['hevy_title']:<45} ← {m['exercisedb_name']} f{m['frame']} [{m['match']}]  {path.relative_to(REPO)}")
    return 0


def cmd_create(args) -> int:
    payload = build_create_payload(args.title, args.type, args.muscle, args.equipment, args.other)
    from scripts.hevy.client import HevyClient

    c = HevyClient()
    existing = [t for t in c.paginate("/exercise_templates", "exercise_templates", page_size=100)
                if t["title"].strip().lower() == args.title.strip().lower()]
    if existing:
        t = existing[0]
        print(f"already exists: {t['title']} ({t['id']}, {'custom' if t['is_custom'] else 'stock'}) — not creating a duplicate")
        return 1
    print(json.dumps(payload, indent=2))
    if not args.apply:
        print("\ndry run — add --apply to create it in Hevy")
        return 0
    res = c.post("/exercise_templates", payload)
    print(f"created: {res}")
    print("next: `candidates` → pick → add to data/exercise-images.json → `export` → attach in the app")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("missing", help="custom exercises with no picture")
    s.add_argument("--folder", help="limit to routines in folders whose title contains this")
    s.set_defaults(fn=cmd_missing)

    s = sub.add_parser("candidates", help="ranked ExerciseDB matches + contact sheet")
    s.add_argument("query")
    s.add_argument("-n", type=int, default=9)
    s.add_argument("--refresh", action="store_true", help="re-download the catalog")
    s.set_defaults(fn=cmd_candidates)

    s = sub.add_parser("frames", help="every frame of one ExerciseDB GIF")
    s.add_argument("exercisedb_id")
    s.set_defaults(fn=cmd_frames)

    s = sub.add_parser("export", help="write mapped pictures to out/exercise-images/")
    s.add_argument("--title", help="only this Hevy exercise")
    s.set_defaults(fn=cmd_export)

    s = sub.add_parser("create", help="create a custom exercise in Hevy (dry run unless --apply)")
    s.add_argument("title")
    s.add_argument("--type", required=True, choices=HEVY_TYPES)
    s.add_argument("--muscle", required=True, choices=HEVY_MUSCLES)
    s.add_argument("--equipment", default="none", choices=HEVY_EQUIPMENT)
    s.add_argument("--other", nargs="*", default=[], help="secondary muscle groups")
    s.add_argument("--apply", action="store_true")
    s.set_defaults(fn=cmd_create)

    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
