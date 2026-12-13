"""Loads he can actually put on a bar or a belt, and ranged top sets at the lid (FB 2026-12-05)."""
import unittest

from scripts.hevy.load_checks import check_spec, lid_of
from scripts.hevy.units import lb_to_kg


def _spec(name, tier, loads, display_load=None, warmups=()):
    ex = {"name": name, "tier": tier,
          "sets": [{"type": "warmup", "weight_kg": lb_to_kg(w), "reps": 5} for w in warmups]
          + [{"type": "normal", "weight_kg": lb_to_kg(w), "reps": 3} for w in loads]}
    if display_load:
        ex["display_load"] = display_load
    return {"prescriptions": [{"week": 1, "day": "D1", "exercises": [ex]}]}


class PlateLoadableTests(unittest.TestCase):
    def test_barbell_moves_in_5s(self):
        self.assertEqual(check_spec(_spec("Low-bar Squat", "primary", [425, 335])), [])
        self.assertEqual(len(check_spec(_spec("Low-bar Squat", "primary", [137.5]))), 1)

    def test_belt_moves_in_2_5s_and_bodyweight_warmup_passes(self):
        self.assertEqual(check_spec(_spec("Weighted Dip", "primary", [92.5], warmups=[1])), [])
        self.assertEqual(len(check_spec(_spec("Weighted Dip", "primary", [67]))), 1)

    def test_bodyweight_working_sets_at_1_lb_pass(self):
        self.assertEqual(check_spec(_spec("Weighted Pull-up", "primary", [1, 1, 1])), [])

    def test_accessories_are_not_checked(self):
        self.assertEqual(check_spec(_spec("Lat Pulldown (Cable)", "accessory", [137.5])), [])


class TopSetAtTheLidTests(unittest.TestCase):
    def test_lid_parsing(self):
        self.assertEqual(lid_of("405 -> 425"), 425)
        self.assertEqual(lid_of("BW+115 -> BW+125"), 125)
        self.assertIsNone(lid_of("430 (floor only)"))

    def test_floor_in_the_app_is_refused(self):
        self.assertEqual(len(check_spec(_spec("Comp Bench", "primary", [255], "255 -> 265"))), 1)
        self.assertEqual(check_spec(_spec("Comp Bench", "primary", [265, 215], "255 -> 265")), [])


if __name__ == "__main__":
    unittest.main()
