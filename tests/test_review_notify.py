"""`review-summary`: every block review opens with a five-part bullet summary, and the noon
Telegram sends exactly that."""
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

---

## 1. What's been done
- not a summary bullet
"""


class SummaryTests(unittest.TestCase):
    def test_a_complete_summary_passes(self):
        self.assertEqual(rn.problems(REVIEW), [])

    def test_parts_read_bullets_and_wrapped_lines_and_stop_at_the_rule(self):
        p = rn.parts(rn.summary_block(REVIEW))
        self.assertEqual(p["improve"], ["**Sumo** ran 10 over the lid on W3."])
        self.assertEqual(sum(len(v) for v in p.values()), 5)

    def test_missing_summary_and_missing_part_are_named(self):
        self.assertIn("no `## Summary`", rn.problems("# Review\n\n## 1. What's been done\n")[0])
        broken = REVIEW.replace("**❓ Questions for you**\n- Did the back say anything?\n", "")
        self.assertEqual(rn.problems(broken), ["Summary is missing ❓ Questions for you"])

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


if __name__ == "__main__":
    unittest.main()
