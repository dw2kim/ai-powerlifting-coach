"""Block handover readiness — the check that would have caught B7 arriving with nothing.

B6 ended Fri 2026-10-30 with no block review and a `next-block-draft.json` four blocks out
of date (2026-Q3-B04, from July). B7 was due to start Mon 2026-11-02. Nothing in the repo
said a word, and the athlete had to ask.

Two separate defects, one test file:
  1. nothing checked that a block had ended without a review or a draft  -> handover.py
  2. `draft_next_block`'s guard could only ever fire on the W4 Sunday, because
     `geometry()` clamps week_no to the block length -> one missed firing was permanent.
"""
import json
import unittest
from datetime import date
from unittest import mock

from scripts.review import draft_next_block, handover


def _block(block_id="2026-Q4-B06", start="2026-09-28", weeks=5, final_days=("D1", "D2", "D3", "D4")):
    return {
        "block_id": block_id,
        "start_date": start,
        "weeks": weeks,
        "prescriptions": [{"week": weeks, "day": d, "exercises": []} for d in final_days],
    }


class BlockEndTests(unittest.TestCase):
    def test_end_is_the_last_prescribed_day_of_the_final_week(self):
        # W1 Mon 2026-09-28 + 4 weeks, D4 = Friday -> 2026-10-30, which is what B6 did.
        self.assertEqual(handover.block_end(_block()), date(2026, 10, 30))

    def test_a_final_week_that_drops_days_ends_earlier(self):
        # B5 W6 ran D1 + D2 only. The end date must not claim a Friday it never trained.
        self.assertEqual(
            handover.block_end(_block(final_days=("D1", "D2"))), date(2026, 10, 27))


class DraftStatusTests(unittest.TestCase):
    def _with_draft(self, payload, archived=()):
        m = mock.mock_open(read_data=json.dumps(payload))
        return mock.patch.object(handover, "DRAFT_JSON", mock.MagicMock(
            exists=lambda: True, read_text=lambda: json.dumps(payload))), \
            mock.patch.object(handover, "_archived_ids", lambda: set(archived))

    def test_a_draft_of_an_archived_block_is_stale_not_present(self):
        """The actual B6 bug: the draft said 2026-Q3-B04, which had been archived in August."""
        d, a = self._with_draft({"block_id": "2026-Q3-B04"}, archived={"2026-Q3-B04"})
        with d, a:
            self.assertEqual(handover.draft_status("2026-Q4-B06"), ("stale", "2026-Q3-B04"))

    def test_a_draft_of_the_running_block_is_stale(self):
        d, a = self._with_draft({"block_id": "2026-Q4-B06"})
        with d, a:
            self.assertEqual(handover.draft_status("2026-Q4-B06")[0], "stale")

    def test_a_draft_of_an_unseen_next_block_is_current(self):
        d, a = self._with_draft({"block_id": "2026-Q4-B07"}, archived={"2026-Q4-B06"})
        with d, a:
            self.assertEqual(handover.draft_status("2026-Q4-B06"), ("current", "2026-Q4-B07"))

    def test_missing_file_is_missing(self):
        with mock.patch.object(handover, "DRAFT_JSON",
                               mock.MagicMock(exists=lambda: False)):
            self.assertEqual(handover.draft_status("x"), ("missing", None))


class StateTests(unittest.TestCase):
    def _state(self, today, draft="stale", review=False):
        with mock.patch.object(handover, "draft_status", lambda _: (draft, "2026-Q3-B04")), \
             mock.patch.object(handover, "REVIEWS", mock.MagicMock(
                 __truediv__=lambda s, o: mock.MagicMock(exists=lambda: review))):
            return handover.state(_block(), date.fromisoformat(today))

    def test_silent_before_the_penultimate_week(self):
        st = self._state("2026-10-17")          # B6 W3
        self.assertFalse(st["active"])
        self.assertEqual(handover.render(st), "")

    def test_nags_in_the_penultimate_week_but_does_not_block(self):
        st = self._state("2026-10-24")          # B6 W4 Saturday
        self.assertTrue(st["active"])
        self.assertFalse(st["ended"])
        self.assertEqual(handover.blocking(st), [])
        self.assertIn("STALE", handover.render(st))

    def test_blocks_once_the_block_has_ended_with_no_review_and_no_draft(self):
        st = self._state("2026-10-31")          # the Saturday after B6 ended
        self.assertTrue(st["ended"])
        self.assertEqual(len(handover.blocking(st)), 2)
        self.assertIn("no review", " ".join(handover.blocking(st)))

    def test_week_no_keeps_counting_past_the_end_unlike_geometry(self):
        """geometry() clamps to the block length; a handover warning must outlive the block."""
        # B6 W1 Monday was 2026-09-28; 2026-11-08 is 41 days on = week 6, past the 5-week block.
        self.assertEqual(self._state("2026-11-08")["week_no"], 6)

    def test_a_current_draft_and_a_written_review_clear_it(self):
        st = self._state("2026-10-31", draft="current", review=True)
        self.assertEqual(handover.blocking(st), [])
        self.assertIn("✅", handover.render(st))


class ProvisionalReviewTests(unittest.TestCase):
    """`review-with-draft`: the end-of-W4 run writes a W1–W4 review with a PROVISIONAL banner."""

    def _state(self, first_line):
        import tempfile
        from pathlib import Path
        d = Path(tempfile.mkdtemp())
        (d / "2026-Q4-B06.md").write_text(first_line + "\n\n# Review\n")
        with mock.patch.object(handover, "draft_status", lambda _: ("current", "2026-Q4-B07")), \
             mock.patch.object(handover, "REVIEWS", d):
            return handover.state(_block(), date.fromisoformat("2026-10-24"))

    def test_a_provisional_review_reads_as_written_for_w1_w4(self):
        st = self._state("> ⚠️ PROVISIONAL REVIEW — W1–W4 only, written end of W4 with the next-block draft.")
        self.assertTrue(st["review_present"])
        self.assertTrue(st["review_provisional"])
        self.assertIn("W1–W4", handover.render(st))

    def test_a_finished_review_is_not_provisional(self):
        st = self._state("# 2026-Q4-B06 review")
        self.assertFalse(st["review_provisional"])
        self.assertIn("✅ Block review written", handover.render(st))


class DraftGuardCatchUpTests(unittest.TestCase):
    """The guard: W4 Fri once D4 is logged, W4 Sat regardless (`draft-before-the-weekend`), catch-up
    after that while the draft is missing or stale, and never over a current draft.

    B6 calendar: W4 Fri 2026-10-23, Sat 10-24, Sun 10-25; W5 Fri 10-30, Sat 10-31."""

    def _guard(self, today, draft="stale", block=None, sessions=()):
        blk = block or _block()
        with mock.patch.object(draft_next_block, "CURRENT_BLOCK", mock.MagicMock(
                read_text=lambda: json.dumps(blk))), \
             mock.patch.object(draft_next_block, "load_window", lambda s, e: [
                 w for w in sessions if s <= w["start_time"][:10] <= e]), \
             mock.patch.object(handover, "draft_status", lambda _: (draft, "2026-Q3-B04")):
            return draft_next_block.evaluate_guard(date.fromisoformat(today), force=False)

    @staticmethod
    def _s(day, title="W4-D4 Sumo"):
        return {"start_time": f"{day}T11:30:00+00:00", "title": title}

    def test_friday_fires_once_d4_is_logged(self):
        proceed, geo = self._guard("2026-10-23", sessions=[self._s("2026-10-23")])
        self.assertTrue(proceed)
        self.assertIn("on time", geo["reason"])

    def test_friday_waits_when_d4_slipped(self):
        proceed, geo = self._guard("2026-10-23", sessions=[self._s("2026-10-22", "W4-D3 Dip")])
        self.assertFalse(proceed)
        self.assertIn("waiting", geo["reason"])

    def test_a_weekend_makeup_is_not_d4(self):
        self.assertFalse(self._guard("2026-10-23", sessions=[self._s("2026-10-23", "Make-up W4")])[0])

    def test_saturday_is_the_deadline_logged_or_not(self):
        proceed, geo = self._guard("2026-10-24")
        self.assertTrue(proceed)
        self.assertIn("deadline", geo["reason"])

    def test_saturday_is_a_no_op_after_a_friday_draft(self):
        proceed, geo = self._guard("2026-10-24", draft="current")
        self.assertFalse(proceed)
        self.assertIn("already drafted", geo["reason"])

    def test_silent_in_earlier_weeks_and_on_weekdays(self):
        self.assertFalse(self._guard("2026-10-17")[0])   # W3 Saturday
        self.assertFalse(self._guard("2026-10-22")[0])   # W4 Thursday
        self.assertFalse(self._guard("2026-10-26")[0])   # W5 Monday

    def test_catches_up_after_the_target_week_while_the_draft_is_stale(self):
        """The regression: a missed firing used to mean silence forever."""
        for d in ("2026-10-30", "2026-10-31", "2026-11-07"):
            proceed, geo = self._guard(d)
            self.assertTrue(proceed, f"{d} should catch up")
            self.assertIn("catch-up", geo["reason"])

    def test_catch_up_stops_once_a_current_draft_exists(self):
        self.assertFalse(self._guard("2026-10-31", draft="current")[0])

    def test_catch_up_also_covers_a_missing_draft(self):
        self.assertTrue(self._guard("2026-10-31", draft="missing")[0])

    def test_a_moved_last_session_is_found(self):
        """B8 W3 style: D4 moved to Wednesday via the prescription's own weekday."""
        blk = _block(weeks=5)
        blk["prescriptions"] += [{"week": 4, "day": "D1", "exercises": []},
                                 {"week": 4, "day": "D4", "weekday": "Wed", "exercises": []},
                                 {"week": 4, "day": "F1", "optional": True, "exercises": []}]
        label, due = draft_next_block.last_session(blk, 4)
        self.assertEqual((label, due), ("D4", date(2026, 10, 21)))


class ReviewGuardTests(unittest.TestCase):
    """The noon review (`review-before-the-draft`): same W4 calendar as the draft, done once the
    running block's review exists. B6 calendar: W4 Fri 2026-10-23, Sat 10-24."""

    def _guard(self, today, reviewed=False, draft="stale", sessions=()):
        blk = _block()
        with mock.patch.object(draft_next_block, "CURRENT_BLOCK", mock.MagicMock(
                read_text=lambda: json.dumps(blk))), \
             mock.patch.object(draft_next_block, "load_window", lambda s, e: [
                 w for w in sessions if s <= w["start_time"][:10] <= e]), \
             mock.patch.object(draft_next_block, "review_present", lambda _: reviewed), \
             mock.patch.object(handover, "draft_status", lambda _: (draft, "2026-Q3-B04")):
            return draft_next_block.evaluate_guard(date.fromisoformat(today), force=False, kind="review")

    D4 = {"start_time": "2026-10-23T11:30:00+00:00", "title": "W4-D4 Sumo"}

    def test_w4_friday_noon_fires_once_d4_is_logged(self):
        proceed, geo = self._guard("2026-10-23", sessions=[self.D4])
        self.assertTrue(proceed)
        self.assertEqual(geo["guard_for"], "review")

    def test_friday_waits_for_d4(self):
        self.assertFalse(self._guard("2026-10-23")[0])

    def test_saturday_is_a_no_op_after_the_friday_review(self):
        proceed, geo = self._guard("2026-10-24", reviewed=True)
        self.assertFalse(proceed)
        self.assertIn("already reviewed", geo["reason"])

    def test_a_current_draft_means_the_review_is_done_too(self):
        self.assertFalse(self._guard("2026-10-24", draft="current")[0])

    def test_the_evening_draft_guard_ignores_the_noon_review(self):
        """The noon review must not stop the evening draft: the draft guard keys on the draft."""
        blk = _block()
        with mock.patch.object(draft_next_block, "CURRENT_BLOCK", mock.MagicMock(
                read_text=lambda: json.dumps(blk))), \
             mock.patch.object(draft_next_block, "load_window", lambda s, e: [self.D4]), \
             mock.patch.object(draft_next_block, "review_present", lambda _: True), \
             mock.patch.object(handover, "draft_status", lambda _: ("stale", "2026-Q3-B04")):
            self.assertTrue(draft_next_block.evaluate_guard(date(2026, 10, 23), force=False)[0])


if __name__ == "__main__":
    unittest.main()
