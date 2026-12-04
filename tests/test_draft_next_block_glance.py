"""The Telegram glance must report the working top set, not the warm-up ramp."""
import unittest

from scripts.review.draft_next_block import _glance, _top_set


def _block():
    kg = lambda lb: lb / 2.20462  # noqa: E731
    sets = [{"type": "warmup", "weight_kg": kg(135), "reps": 8},
            {"type": "warmup", "weight_kg": kg(315), "reps": 3},
            {"type": "normal", "weight_kg": kg(405), "reps": 3, "rpe": 7},
            {"type": "normal", "weight_kg": kg(335), "reps": 4, "rpe": 7}]
    return {"weeks": 5, "prescriptions": [
        {"week": w, "day": "D1", "exercises": [{"name": "Low-bar Squat", "sets": sets}]} for w in (1, 4)]}


class GlanceTest(unittest.TestCase):
    def test_top_set_skips_warmups(self):
        self.assertEqual(_top_set(_block(), 1, "Low-bar Squat")["reps"], 3)

    def test_glance_shows_working_load(self):
        g = _glance(_block())
        self.assertIn("405×3@7", g)
        self.assertNotIn("135×8", g)


if __name__ == "__main__":
    unittest.main()
