import unittest

from skilllint.rules import RULES, lint_text

GOOD = """---
name: pdf-tools
description: Fills, splits and merges PDF files. Use when the user asks to work with a PDF document.
allowed-tools: [Bash, Read]
---

# PDF tools

## Steps

1. Inspect the file.
2. Run the script.
"""


def lint(text, directory="pdf-tools", siblings=()):
    return lint_text("/skills/pdf-tools/SKILL.md", text, directory=directory, siblings=siblings)


def rules(report):
    return [finding.rule for finding in report.findings]


class NameTest(unittest.TestCase):
    def test_good_name_scores_perfect(self):
        report = lint(GOOD)
        self.assertEqual(report.findings, [])
        self.assertEqual(report.score, 100)
        self.assertEqual(report.grade, "A")

    def test_missing_name(self):
        report = lint(GOOD.replace("name: pdf-tools\n", ""))
        self.assertIn("SK003", rules(report))

    def test_bad_case(self):
        report = lint(GOOD.replace("pdf-tools", "PDF_Tools"))
        self.assertIn("SK004", rules(report))

    def test_double_hyphen(self):
        report = lint(GOOD.replace("pdf-tools", "pdf--tools"))
        self.assertIn("SK004", rules(report))

    def test_too_long(self):
        long_name = "a" * 70
        report = lint(GOOD.replace("pdf-tools", long_name), directory=long_name)
        self.assertIn("SK005", rules(report))

    def test_folder_mismatch(self):
        report = lint(GOOD, directory="something-else")
        self.assertIn("SK006", rules(report))


class DescriptionTest(unittest.TestCase):
    def test_missing(self):
        report = lint(GOOD.replace(
            "description: Fills, splits and merges PDF files. Use when the user asks to work with a PDF document.\n", ""
        ))
        self.assertIn("SK007", rules(report))

    def test_too_long(self):
        report = lint(GOOD.replace("Fills, splits and merges PDF files.", "x" * 1100))
        self.assertIn("SK008", rules(report))

    def test_too_short(self):
        report = lint(GOOD.replace(
            "Fills, splits and merges PDF files. Use when the user asks to work with a PDF document.", "PDFs."
        ))
        self.assertIn("SK009", rules(report))

    def test_first_person(self):
        report = lint(GOOD.replace("Fills, splits", "I fill, split"))
        self.assertIn("SK010", rules(report))

    def test_no_trigger(self):
        report = lint(GOOD.replace(" Use when the user asks to work with a PDF document.", " Handles PDFs well."))
        self.assertIn("SK011", rules(report))

    def test_markup(self):
        report = lint(GOOD.replace("Fills, splits", "Fills <b>and</b> splits"))
        self.assertIn("SK016", rules(report))


class BodyTest(unittest.TestCase):
    def test_empty_body(self):
        report = lint("---\nname: pdf-tools\ndescription: Use when the user asks for a PDF.\n---\n")
        self.assertIn("SK018", rules(report))

    def test_huge_body(self):
        report = lint(GOOD + "\n" + "word " * 6000)
        self.assertIn("SK012", rules(report))

    def test_no_headings(self):
        report = lint(GOOD.replace("# PDF tools", "PDF tools").replace("## Steps", "Steps"))
        self.assertIn("SK019", rules(report))

    def test_absolute_path(self):
        report = lint(GOOD + "\nRun `/Users/amer/tools/fill.py`.\n")
        self.assertIn("SK014", rules(report))


class ReferenceTest(unittest.TestCase):
    def test_missing_reference(self):
        report = lint(GOOD + "\nSee [the guide](references/guide.md).\n")
        self.assertIn("SK013", rules(report))

    def test_urls_and_anchors_ignored(self):
        report = lint(GOOD + "\nSee [site](https://example.com/a.md) and [top](#steps).\n")
        self.assertNotIn("SK013", rules(report))

    def test_allowed_tools_must_be_list(self):
        report = lint(GOOD.replace("allowed-tools: [Bash, Read]", "allowed-tools: Bash, Read"))
        self.assertIn("SK017", rules(report))


class DuplicateTest(unittest.TestCase):
    def test_duplicate_name(self):
        report = lint(GOOD, siblings=["pdf-tools"])
        self.assertIn("SK015", rules(report))

    def test_other_names_are_fine(self):
        report = lint(GOOD, siblings=["excel-tools"])
        self.assertNotIn("SK015", rules(report))


class FrontmatterErrorTest(unittest.TestCase):
    def test_missing_frontmatter_is_error(self):
        report = lint("# no header\n")
        self.assertIn("SK001", rules(report))
        self.assertEqual(report.score, 80)

    def test_every_rule_has_metadata(self):
        for rule, meta in RULES.items():
            self.assertIn(meta["severity"], {"error", "warning", "info"})
            self.assertTrue(meta["title"])


if __name__ == "__main__":
    unittest.main()
