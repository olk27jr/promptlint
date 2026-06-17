import unittest

from promptlint import rules


SAMPLE = """# System

Be terse.

## Rules

Answer in one paragraph.

## Rules

No extra sections.
"""


class ParseSectionsTest(unittest.TestCase):
    def test_counts_headings(self):
        sections = rules.parse_sections(SAMPLE)
        self.assertEqual([item.heading for item in sections], ["System", "Rules", "Rules"])

    def test_body_attached_to_nearest_heading(self):
        sections = rules.parse_sections(SAMPLE)
        self.assertIn("Be terse.", sections[0].body)


class RuleTest(unittest.TestCase):
    def test_duplicate_heading(self):
        found = rules.lint_text(SAMPLE, "sample.md")
        self.assertEqual([item.rule for item in found], ["duplicate-heading"])

    def test_empty_section(self):
        text = "## Empty\n\n## Filled\n\nbody\n"
        found = rules.lint_text(text, "sample.md")
        self.assertEqual([item.rule for item in found], ["empty-section"])

    def test_long_line(self):
        text = "# Title\n\n" + "x" * 40 + "\n"
        found = rules.lint_text(text, "sample.md", max_line=20)
        self.assertIn("long-line", [item.rule for item in found])

    def test_token_budget(self):
        text = "# Title\n\n" + "word " * 30 + "\n"
        found = rules.lint_text(text, "sample.md", max_tokens=10)
        self.assertIn("token-budget", [item.rule for item in found])

    def test_missing_headings(self):
        found = rules.lint_text("just prose\n", "sample.md")
        self.assertEqual([item.rule for item in found], ["no-headings"])

    def test_clean_file_has_no_findings(self):
        self.assertEqual(rules.lint_text("# Title\n\nSome body text.\n", "sample.md"), [])


class EstimateTest(unittest.TestCase):
    def test_blank_is_zero(self):
        self.assertEqual(rules.estimate_tokens("   \n"), 0)

    def test_rounds_up(self):
        self.assertEqual(rules.estimate_tokens("abcde"), 2)


if __name__ == "__main__":
    unittest.main()
