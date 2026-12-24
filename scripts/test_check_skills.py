from pathlib import Path
import tempfile
import unittest

from check_skills import check


class PackageTests(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        self.root = Path(fixture.name)
        self.package = self.root / "skills" / "example-skill"
        self.package.mkdir(parents=True)
        (self.package / "README.md").write_text("# Example\n", encoding="utf-8")
        self.entry = self.package / "SKILL.md"
        self.valid = "---\nname: example-skill\ndescription: >\n  A useful skill\n  for review.\nargument-hint: An input\n---\n# Workflow\n"
        self.entry.write_text(self.valid, encoding="utf-8")
        self.index = self.root / "README.md"
        self.index.write_text("[Example](skills/example-skill/README.md)\n", encoding="utf-8")

    def test_valid_package_including_client_extension(self):
        self.assertEqual(check(self.root), (1, []))

    def test_missing_entry_and_readme(self):
        self.entry.unlink()
        (self.package / "README.md").unlink()
        _, errors = check(self.root)
        self.assertEqual(len(errors), 2)
        self.assertTrue(all("missing" in e for e in errors))

    def test_invalid_metadata(self):
        cases = [
            ("name: example-skill", "name: other-skill", "does not match directory"),
            ("name: example-skill", "name: Example--skill", "invalid name"),
            ("description: >\n  A useful skill\n  for review.", "description: false", "description must be"),
            ("description: >\n  A useful skill\n  for review.", "description: '" + "a" * 1025 + "'", "description must be"),
            ("description: >\n  A useful skill\n  for review.", "description: [", "invalid YAML"),
        ]
        for old, new, expected in cases:
            with self.subTest(expected=expected, new=new[:40]):
                self.entry.write_text(self.valid.replace(old, new), encoding="utf-8")
                self.assertTrue(any(expected in e for e in check(self.root)[1]))

    def test_missing_frontmatter_or_body(self):
        for text, expected in (("# Workflow", "missing YAML"), (self.valid.removesuffix("# Workflow\n"), "missing instruction body")):
            with self.subTest(expected=expected):
                self.entry.write_text(text, encoding="utf-8")
                self.assertTrue(any(expected in e for e in check(self.root)[1]))

    def test_duplicate_missing_and_unknown_index_entries(self):
        link = self.index.read_text()
        self.index.write_text(link + link, encoding="utf-8")
        self.assertTrue(any("found 2" in e for e in check(self.root)[1]))
        self.index.write_text("[Unknown](skills/unknown/README.md)\n", encoding="utf-8")
        _, errors = check(self.root)
        self.assertTrue(any("found 0" in e for e in errors))
        self.assertTrue(any("unknown package" in e for e in errors))

    def test_compatibility_symlink_is_not_counted_twice(self):
        (self.package.parent / "alias").symlink_to(self.package.name, target_is_directory=True)
        self.assertEqual(check(self.root), (1, []))


if __name__ == "__main__":
    unittest.main()
