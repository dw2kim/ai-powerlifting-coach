import tempfile
import unittest
from pathlib import Path

from scripts.review.back_checks import load_injections


class LoadInjectionsTests(unittest.TestCase):
    def _load(self, rows: str) -> list[dict]:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "injections.md"
            path.write_text(rows)
            return load_injections(path)

    def test_markdown_emphasis_is_normalized_before_validation(self):
        injections = self._load(
            "| 2026-08-28 | **given** | _lower back_ | **anesthetic** | note |\n"
        )

        self.assertEqual(
            injections,
            [{
                "date": "2026-08-28",
                "status": "given",
                "site": "lower back",
                "agent": "anesthetic",
            }],
        )

    def test_cancelled_and_unknown_statuses_are_ignored(self):
        injections = self._load(
            "| 2026-08-28 | **cancelled** | lower back | anesthetic | note |\n"
            "| 2026-09-11 | delayed | lower back | anesthetic | note |\n"
        )

        self.assertEqual(injections, [])


if __name__ == "__main__":
    unittest.main()


class LiftFromPlanTests(unittest.TestCase):
    """The axial lift a date's plan names, honouring a week that moves a day (B8 W3: sumo on Wed)."""

    def _plan(self, block):
        import json
        from unittest import mock
        from scripts.review import back_checks
        tmp = Path(tempfile.mkdtemp()) / "block.json"
        tmp.write_text(json.dumps(block))
        return mock.patch.object(back_checks, "BLOCK_JSON", tmp), back_checks

    def test_a_prescription_weekday_moves_the_lift(self):
        block = {"start_date": "2026-12-07", "weeks": 5,
                 "days": [{"label": "D1", "weekday": "Mon"}, {"label": "D4", "weekday": "Fri"}],
                 "prescriptions": [
                     {"week": 3, "day": "D1", "exercises": [{"name": "Low-bar Squat"}]},
                     {"week": 3, "day": "D4", "weekday": "Wed", "exercises": [{"name": "Sumo Deadlift"}]},
                     {"week": 4, "day": "D4", "exercises": [{"name": "Sumo Deadlift"}]}]}
        patch, bc = self._plan(block)
        with patch:
            self.assertEqual(bc._lift_from_plan("2026-12-21"), "squat")   # W3 Mon
            self.assertEqual(bc._lift_from_plan("2026-12-23"), "sumo")    # W3 Wed (moved)
            self.assertEqual(bc._lift_from_plan("2026-12-25"), "")        # W3 Fri: nothing now
            self.assertEqual(bc._lift_from_plan("2027-01-01"), "sumo")    # W4 Fri: the split's


class ByExceptionTests(unittest.TestCase):
    """`back-check-by-exception` (FB 2026-12-04): from that date, silence reads as fine."""

    def test_silent_sessions_after_the_cutoff_are_not_missing(self):
        from unittest import mock
        from scripts.review import back_checks as bc
        sessions = [{"date": "2026-11-27", "lift": "sumo"}, {"date": "2026-12-07", "lift": "squat"},
                    {"date": "2026-12-11", "lift": "sumo"}]
        checks = [bc.Check("2026-12-11", "sumo", "tight", "")]
        with mock.patch.object(bc, "axial_sessions", return_value=sessions), \
                mock.patch.object(bc, "load_injections", return_value=[]):
            comp = bc.compliance("2026-11-23", "2026-12-12", checks)
        self.assertEqual(comp["missing"], ["2026-11-27"])          # before the cutoff: still owed
        by = {r["session_date"]: r for r in comp["sessions"]}
        self.assertTrue(by["2026-12-07"]["silent"])
        self.assertEqual(by["2026-12-07"]["status"], "fine")
        self.assertEqual(by["2026-12-11"]["status"], "tight")    # a report still counts
