"""`review-summary`: every block review opens with a six-part bullet summary, and the noon
Telegram sends exactly that. `coach-thinking`: 🎯 ends on a "Coach:" line, and the review has a
`## Coach's thinking` section."""
import unittest

from scripts.review import review_notify as rn

REVIEW = """> ⚠️ PROVISIONAL REVIEW — W1–W4 only, written end of W4 with the next-block draft. W5 addendum at finalization.
# Block 8 Review

> **The one-sentence verdict:** the squat came home.

---

## Summary

**🔧 Improve**
- **Sumo** ran 10 over the lid
  on W3.

**✅ Did well**
- Squat 465×3 @8 & bench <300

**➡️ Continue**
- Paused bench.

**❓ Questions for you**
- Did the back say anything?

**📌 Worth mentioning**
- Face pull @9.

**🎯 Where this is going**
- B9: sumo 455×3 @8.
- **Coach:** the squat is home. Keep it there.

---

## 1. What's been done
- not a summary bullet

## Coach's thinking
- why the loads
"""


class SummaryTests(unittest.TestCase):
    def test_a_complete_summary_passes(self):
        self.assertEqual(rn.problems(REVIEW), [])

    def test_parts_read_bullets_and_wrapped_lines_and_stop_at_the_rule(self):
        p = rn.parts(rn.summary_block(REVIEW))
        self.assertEqual(p["improve"], ["**Sumo** ran 10 over the lid on W3."])
        self.assertEqual(sum(len(v) for v in p.values()), 7)

    def test_missing_summary_and_missing_part_are_named(self):
        self.assertIn("no `## Summary`", rn.problems("# Review\n\n## 1. What's been done\n")[0])
        broken = REVIEW.replace("**❓ Questions for you**\n- Did the back say anything?\n", "")
        self.assertEqual(rn.problems(broken), ["Summary is missing ❓ Questions for you"])

    def test_where_this_is_going_needs_a_coach_line_and_the_body_a_thinking_section(self):
        no_line = REVIEW.replace("- **Coach:** the squat is home. Keep it there.\n", "")
        self.assertEqual(rn.problems(no_line), [
            "Summary's 🎯 Where this is going needs a last bullet starting \"Coach:\" (rule coach-thinking)"])
        no_section = REVIEW.replace("## Coach's thinking\n- why the loads\n", "")
        self.assertEqual(rn.problems(no_section), ["no `## Coach's thinking` section (rule coach-thinking)"])
        not_last = REVIEW.replace("- B9: sumo 455×3 @8.\n- **Coach:** the squat is home. Keep it there.\n",
                                  "- **Coach:** the squat is home.\n- B9: sumo 455×3 @8.\n")
        self.assertEqual(rn.problems(not_last), [
            "Summary's 🎯 Where this is going needs a last bullet starting \"Coach:\" (rule coach-thinking)"])
        coaching = REVIEW.replace("- **Coach:** the squat is home. Keep it there.\n", "- Coaching cues held up.\n")
        self.assertEqual(len(rn.problems(coaching)), 1)
        for ok in ("- Coach: plain.\n", "- *Coach*: italic.\n", "- **coach** : spaced.\n"):
            variant = REVIEW.replace("- **Coach:** the squat is home. Keep it there.\n", ok)
            self.assertEqual(rn.problems(variant), [], ok)
        no_part = REVIEW.replace("**🎯 Where this is going**\n- B9: sumo 455×3 @8.\n"
                                 "- **Coach:** the squat is home. Keep it there.\n", "")
        self.assertEqual(rn.problems(no_part), ["Summary is missing 🎯 Where this is going"])

    def test_a_part_with_no_bullet_fails(self):
        empty = REVIEW.replace("- Paused bench.\n", "")
        self.assertEqual(rn.problems(empty), ["Summary's ➡️ Continue has no bullet"])

    def test_message_is_escaped_html_and_flags_provisional(self):
        m = rn.message("2026-Q4-B08", REVIEW, "https://example/pull/9")
        self.assertIn("(W1–W4, provisional)", m)
        self.assertIn("The squat came home.", m)
        self.assertIn("• <b>Sumo</b> ran 10 over the lid on W3.", m)
        self.assertIn("465×3 @8 &amp; bench &lt;300", m)
        self.assertIn("PR: https://example/pull/9", m)
        self.assertNotIn("not a summary bullet", m)
        self.assertIn("<b>🎯 Where this is going</b>", m)
        self.assertIn("• <b>Coach:</b> the squat is home. Keep it there.", m)


if __name__ == "__main__":
    unittest.main()
