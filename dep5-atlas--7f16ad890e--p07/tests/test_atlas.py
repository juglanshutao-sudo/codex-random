import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from dep5atlas import audit, compare, parse, source_paths


HEADER = "Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/\n"


def clause(pattern, owner, license_name):
    return f"\nFiles: {pattern}\nCopyright: {owner}\nLicense: {license_name}\n"


class ClauseTests(unittest.TestCase):
    def test_shadow_and_unmatched_are_distinct(self):
        # A later broad stanza supersedes a literal exception.
        rules = parse(HEADER + clause("a", "A", "ISC") + clause("*", "B", "Expat")
                      + clause("z*", "C", "GPL-2+") + "\nLicense: ISC\n Body\n")
        report = audit(["a", "b"], rules)
        self.assertEqual([s["state"] for s in report["rules"]],
                         ["shadowed", "active", "unmatched"])
        self.assertEqual([h["id"] for h in report["paths"][0]["chain"]], [1, 2])

    def test_uncovered_and_semantic_diff(self):
        old = parse(HEADER + clause("a\n b", "One", "ISC"))
        new = parse(HEADER + clause("a c", "Two", "ISC"))
        diff = compare(["a", "b", "c", "d"], old, new)
        self.assertEqual([c["reasons"] for c in diff["changes"]],
                         [["copyright", "rule"], ["coverage-lost"], ["coverage-gained"]])
        self.assertEqual(diff["unchanged"], 1)

    def test_line_shifts_and_standalone(self):
        a = HEADER + clause("*", "same", "ISC")
        b = HEADER + "\nLicense: ISC\n Terms\n" + clause("*", "same", "ISC")
        self.assertEqual(compare(["path"], parse(a), parse(b))["unchanged"], 1)

    def test_reject_malformed(self):
        for content in [HEADER, HEADER + "\nFiles: *\nLicense: ISC\n",
                        HEADER + clause("a", "A", "ISC") + "License: Other\n",
                        HEADER + clause(r"a\z", "A", "ISC"), "Heading\n"]:
            with self.subTest(content=content), self.assertRaises(ValueError):
                parse(content)

    def test_tree_and_symlinks(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "src").mkdir()
            (root / "src/a").touch()
            (root / "link").symlink_to("src", target_is_directory=True)
            (root / "broken").symlink_to("absent")
            (root / ".hidden").touch()
            (root / ".git").mkdir()
            (root / ".git/config").touch()
            self.assertEqual(source_paths(root), [".hidden", "broken", "link", "src/a"])
