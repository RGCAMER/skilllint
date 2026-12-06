import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout

from skilllint.cli import main

GOOD = """---
name: pdf-tools
description: Fills, splits and merges PDF files. Use when the user asks to work with a PDF document.
---

# PDF tools

## Steps

1. Inspect the file.
"""

BAD = """---
name: PDF_Tools
description: short
---

text
"""


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def skill(self, folder, text):
        path = os.path.join(self.tmp.name, folder, "SKILL.md")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def run_cli(self, argv):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = main(argv)
        return code, buffer.getvalue()

    def test_clean_skill(self):
        self.skill("pdf-tools", GOOD)
        code, output = self.run_cli([self.tmp.name])
        self.assertEqual(code, 0, output)
        self.assertIn("100/100", output)

    def test_bad_skill_fails(self):
        self.skill("PDF_Tools", BAD)
        code, output = self.run_cli([self.tmp.name])
        self.assertEqual(code, 1)
        self.assertIn("SK004", output)

    def test_strict_fails_on_warnings_only(self):
        text = GOOD.replace(" Use when the user asks to work with a PDF document.", " Handles PDFs.")
        self.skill("pdf-tools", text)
        self.assertEqual(self.run_cli([self.tmp.name])[0], 0)
        self.assertEqual(self.run_cli([self.tmp.name, "--strict"])[0], 1)

    def test_min_score(self):
        text = GOOD.replace(" Use when the user asks to work with a PDF document.", " Handles PDFs.")
        self.skill("pdf-tools", text)
        self.assertEqual(self.run_cli([self.tmp.name, "--min-score", "99"])[0], 1)

    def test_json_output(self):
        self.skill("pdf-tools", GOOD)
        code, output = self.run_cli([self.tmp.name, "--json"])
        payload = json.loads(output)
        self.assertEqual(payload["skills"][0]["score"], 100)
        self.assertEqual(code, 0)

    def test_list_rules(self):
        code, output = self.run_cli(["--list-rules"])
        self.assertEqual(code, 0)
        self.assertIn("SK013", output)

    def test_missing_path(self):
        code, _ = self.run_cli([os.path.join(self.tmp.name, "nope")])
        self.assertEqual(code, 2)

    def test_no_skills_is_quiet_success(self):
        code, output = self.run_cli([self.tmp.name])
        self.assertEqual(code, 0)
        self.assertIn("no SKILL.md", output)

    def test_duplicate_names_reported(self):
        self.skill("one", GOOD)
        self.skill("two", GOOD)
        code, output = self.run_cli([self.tmp.name])
        self.assertEqual(code, 1)
        self.assertIn("SK015", output)

    def test_new_scaffolds_a_clean_skill(self):
        code, output = self.run_cli(["new", "csv-cleaner", "--dir", self.tmp.name])
        self.assertEqual(code, 0, output)
        self.assertIn("100/100", output)
        path = os.path.join(self.tmp.name, "csv-cleaner", "SKILL.md")
        self.assertTrue(os.path.exists(path))
        self.assertEqual(self.run_cli([self.tmp.name])[0], 0)

    def test_new_rejects_bad_name(self):
        code, _ = self.run_cli(["new", "Bad Name", "--dir", self.tmp.name])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
