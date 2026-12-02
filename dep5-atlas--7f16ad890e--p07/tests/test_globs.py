import unittest

from dep5atlas import compile_pattern


class GlobSemantics(unittest.TestCase):
    def test_dep5_witnesses(self):
        for pattern, path, expected in [
            ("*.in", ".hidden/sub/Makefile.in", True),
            ("*.in", "Makefile.in.bak", False),
            ("Makefile.in", "sub/Makefile.in", False),
            ("a?b", "a/b", True),
            ("a?b", "a b", True),
            ("a?b", "a\nb", True),
            ("a*b", "ab", True),
            ("file[12]", "file1", False),
            ("file[12]", "file[12]", True),
            (r"a\*b", "a*b", True),
            (r"a\?b", "a?b", True),
            (r"a\\b", r"a\b", True),
            ("src/", "src/main", False),
            ("!f", "f", False),
            ("!f", "!f", True),
            ("*/README", "README", False),
        ]:
            with self.subTest(pattern=pattern, path=path):
                self.assertEqual(bool(compile_pattern(pattern).fullmatch(path)), expected)

    def test_invalid_escapes(self):
        for pattern in ["x\\", r"foo\q", r"foo\ bar"]:
            with self.subTest(pattern=pattern), self.assertRaises(ValueError):
                compile_pattern(pattern)
