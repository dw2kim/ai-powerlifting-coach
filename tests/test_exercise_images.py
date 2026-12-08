"""Exercise pictures: matching mobility names to the library, framing, and the create payload.

Hevy's public API cannot attach an image to an exercise, so the tool's job ends at a
square JPEG. These tests pin the parts that decide *which* picture and *how* it's cut.
"""
import io
import json
import unittest
from pathlib import Path

from PIL import Image

from scripts.hevy.exercise_images import (
    HEVY_MUSCLES,
    build_create_payload,
    content_box,
    frame_image,
    missing_images,
    rank,
    score,
    slugify,
)

REPO = Path(__file__).resolve().parents[1]

CATALOG = [
    {"exerciseId": "a", "name": "runners stretch"},
    {"exerciseId": "b", "name": "barbell bench press"},
    {"exerciseId": "c", "name": "all fours squad stretch"},
    {"exerciseId": "d", "name": "intermediate hip flexor and quad stretch"},
    {"exerciseId": "e", "name": "Standing Toe Touch"},
    {"exerciseId": "f", "name": "seated wide angle pose sequence"},
    {"exerciseId": "g", "name": "barbell split squat"},
]


def _gif(frames: int = 3, size=(180, 180)) -> bytes:
    """A GIF whose frame k has a black square at a different spot, on white."""
    imgs = []
    for k in range(frames):
        im = Image.new("RGB", size, "white")
        x = 20 + 40 * k
        im.paste((0, 0, 0), (x, 80, x + 20, 100))
        imgs.append(im)
    buf = io.BytesIO()
    imgs[0].save(buf, "GIF", save_all=True, append_images=imgs[1:], duration=100)
    return buf.getvalue()


class MatchingTests(unittest.TestCase):
    def test_synonyms_find_the_mobility_shape(self):
        """'Couch stretch' is called a hip-flexor/quad stretch in a strength library."""
        top = [e["exerciseId"] for _, e in rank("Couch Stretch", CATALOG, 3)]
        self.assertIn("d", top[:2])
        self.assertIn("c", top[:2])

    def test_forward_fold_finds_toe_touch(self):
        self.assertEqual(rank("Standing Forward Fold", CATALOG, 1)[0][1]["exerciseId"], "e")

    def test_middle_split_prefers_the_straddle_over_the_split_squat(self):
        """A stretch beats the strength lift that shares a word."""
        top = rank("Middle Split Hold", CATALOG, 2)
        self.assertEqual(top[0][1]["exerciseId"], "f")

    def test_unrelated_lift_does_not_rank(self):
        self.assertNotIn("b", [e["exerciseId"] for _, e in rank("Half Split Hamstring Stretch", CATALOG)])

    def test_literal_hits_outweigh_synonyms(self):
        self.assertGreater(score("runners stretch", "runners stretch"), score("runners stretch", "toe touch"))


class FramingTests(unittest.TestCase):
    def test_exports_the_requested_frame_square_at_size(self):
        img = frame_image(_gif(), 2, 120, trim=False)
        self.assertEqual(img.size, (120, 120))
        # frame 2's square sits at x=100..120 of 180 → ~67..80 of 120
        self.assertLess(img.getpixel((73, 60))[0], 60)
        self.assertGreater(img.getpixel((20, 60))[0], 200)

    def test_trim_fills_the_thumbnail_with_the_figure(self):
        img = frame_image(_gif(), 0, 100, trim=True)
        dark = sum(1 for x in range(100) for y in range(100) if img.getpixel((x, y))[0] < 60)
        self.assertGreater(dark, 2500)  # untrimmed, a 20px square in 180 would be ~120 px²

    def test_out_of_range_frame_says_how_many_there_are(self):
        with self.assertRaisesRegex(ValueError, "3 frames"):
            frame_image(_gif(3), 3)

    def test_blank_image_keeps_its_full_box(self):
        self.assertEqual(content_box(Image.new("RGB", (50, 40), "white")), (0, 0, 50, 40))


class HevyTests(unittest.TestCase):
    def test_only_custom_exercises_without_a_picture_are_missing(self):
        t = [
            {"title": "Glute Bridge", "is_custom": False, "thumbnail_url": None},
            {"title": "Frog Stretch", "is_custom": True, "thumbnail_url": "https://x/frog.jpg"},
            {"title": "Couch Stretch", "is_custom": True, "thumbnail_url": None},
        ]
        self.assertEqual([x["title"] for x in missing_images(t)], ["Couch Stretch"])

    def test_create_payload_matches_the_api_shape(self):
        p = build_create_payload(" Pancake Stretch ", "duration", "adductors", other=["hamstrings"])
        self.assertEqual(p, {"exercise": {
            "title": "Pancake Stretch", "exercise_type": "duration", "equipment_category": "none",
            "muscle_group": "adductors", "other_muscles": ["hamstrings"],
        }})

    def test_create_payload_rejects_values_the_api_would_refuse(self):
        with self.assertRaises(ValueError):
            build_create_payload("X", "duration", "hip_flexors")
        with self.assertRaises(ValueError):
            build_create_payload("X", "stretch", "adductors")

    def test_slug(self):
        self.assertEqual(slugify("Behind-the-Back Towel Stretch"), "behind-the-back-towel-stretch")


class MappingFileTests(unittest.TestCase):
    def test_mapping_is_complete_and_unique(self):
        data = json.loads((REPO / "data" / "exercise-images.json").read_text())
        titles = [m["hevy_title"] for m in data["images"]]
        self.assertEqual(len(titles), len(set(titles)))
        for m in data["images"]:
            for k in ("hevy_template_id", "exercisedb_id", "exercisedb_name", "frame", "match", "attached"):
                self.assertIn(k, m, f"{m['hevy_title']} missing {k}")
            self.assertIn(m["match"], {"exact", "close", "proxy"})
            self.assertIsInstance(m["frame"], int)

    def test_muscle_enum_has_what_the_mobility_exercises_use(self):
        for m in ("adductors", "hamstrings", "quadriceps", "shoulders", "full_body"):
            self.assertIn(m, HEVY_MUSCLES)


if __name__ == "__main__":
    unittest.main()
