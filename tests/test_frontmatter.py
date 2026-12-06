import unittest

from skilllint.frontmatter import FrontmatterError, parse


class ParseTest(unittest.TestCase):
    def test_basic(self):
        data, body = parse("---\nname: pdf-tools\ndescription: Does things.\n---\n# Body\n")
        self.assertEqual(data["name"], "pdf-tools")
        self.assertEqual(data["description"], "Does things.")
        self.assertTrue(body.startswith("# Body"))

    def test_quoted_values(self):
        data, _ = parse('---\nname: "pdf-tools"\ndescription: \'Use when: asked\'\n---\n')
        self.assertEqual(data["name"], "pdf-tools")
        self.assertEqual(data["description"], "Use when: asked")

    def test_block_scalar_folded(self):
        data, _ = parse("---\ndescription: >-\n  Use when the user asks\n  for a PDF.\n---\n")
        self.assertEqual(data["description"], "Use when the user asks for a PDF.")

    def test_block_scalar_literal(self):
        data, _ = parse("---\ndescription: |\n  line one\n  line two\n---\n")
        self.assertEqual(data["description"], "line one\nline two\n")

    def test_list(self):
        data, _ = parse("---\nallowed-tools:\n  - Bash\n  - Read\n---\n")
        self.assertEqual(data["allowed-tools"], ["Bash", "Read"])

    def test_inline_list(self):
        data, _ = parse("---\nallowed-tools: [Bash, Read]\n---\n")
        self.assertEqual(data["allowed-tools"], ["Bash", "Read"])

    def test_nested_map(self):
        data, _ = parse("---\nmetadata:\n  version: 1.0\n  author: amer\n---\n")
        self.assertEqual(data["metadata"], {"version": "1.0", "author": "amer"})

    def test_comments_are_ignored(self):
        data, _ = parse("---\n# a comment\nname: x\n---\n")
        self.assertEqual(list(data), ["name"])

    def test_no_frontmatter(self):
        with self.assertRaises(FrontmatterError) as ctx:
            parse("# just markdown\n")
        self.assertEqual(ctx.exception.lineno, 1)

    def test_unclosed_frontmatter(self):
        with self.assertRaises(FrontmatterError):
            parse("---\nname: x\n")

    def test_bad_line(self):
        with self.assertRaises(FrontmatterError):
            parse("---\nthis is not yaml\n---\n")


if __name__ == "__main__":
    unittest.main()
