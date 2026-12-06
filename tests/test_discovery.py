import os
import tempfile
import unittest

from skilllint.discovery import find_skills


class DiscoveryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def write(self, *parts):
        path = os.path.join(self.tmp.name, *parts)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("---\nname: x\n---\n")
        return path

    def test_finds_nested_skills(self):
        self.write("a", "SKILL.md")
        self.write("a", "b", "SKILL.md")
        self.assertEqual(len(find_skills(self.tmp.name)), 2)

    def test_skips_node_modules(self):
        self.write("node_modules", "pkg", "SKILL.md")
        self.write("real", "SKILL.md")
        found = find_skills(self.tmp.name)
        self.assertEqual(len(found), 1)
        self.assertIn("real", found[0])

    def test_accepts_a_file(self):
        path = self.write("x", "SKILL.md")
        self.assertEqual(find_skills(path), [path])


if __name__ == "__main__":
    unittest.main()
