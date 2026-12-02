from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

from galley import analyze, parse, proof

ROOT = Path(__file__).resolve().parents[1]


def entry(data, path):
    return next(e for e in data["entries"] if "/".join(l["sort"] for l in e["levels"]) == path)


def native_leaf_text(data):
    """Collapse the proof into print tokens for comparison with raw .ind."""
    items = []
    for e in data["entries"]:
        title = e["levels"][-1]["display"] or e["levels"][-1]["sort"]
        labels = []
        for loc in e["locators"]:
            label = loc["first"] + ("--" + loc["last"] if loc["first"] != loc["last"] else "")
            if loc["style"]:
                label = "\\" + loc["style"] + "{" + label + "}"
            labels.append(label)
        items.append(title + ", " + ", ".join(labels))
    return items


class Galley(unittest.TestCase):
    def test_kernel_against_unstyled_native(self):
        base = ROOT / "evidence/v0"
        for imp, filename in [(True, "default.ind"), (False, "no-implicit.ind")]:
            native = (base / filename).read_text()
            data = analyze((base / "kernel.idx").read_text(), imp)
            for item in native_leaf_text(data):
                self.assertIn("item " + item + "\n", native)
            self.assertEqual(data["accepted"], 31)
            self.assertEqual(entry(data, "explicit")["locators"][0]["lines"], [10, 11, 12])
            self.assertEqual(entry(data, "styled")["locators"][1]["lines"], [18, 20])
            self.assertEqual(entry(data, "duplicate")["locators"][0]["lines"], [28, 29])
            mixed = entry(data, "mixed")["locators"]
            self.assertEqual([l["lines"] for l in mixed], [[6, 7], [8, 9]])
            self.assertEqual(mixed[1]["anchors"], [{"open": 6, "close": 9}])

    def test_native_book_trace(self):
        data = analyze((ROOT / "examples/book.idx").read_text())
        self.assertFalse(data["diagnostics"])
        self.assertEqual(entry(data, "paper/grain")["locators"][0]["anchors"], [{"open": 3, "close": 7}])
        self.assertEqual(entry(data, "binding")["locators"][0]["lines"], [4, 6, 8])
        self.assertEqual(entry(data, "paratext")["records"][0]["types"], ("lower-roman",))
        self.assertEqual(entry(data, "paper/proof")["records"][0]["line"], 12)

    def test_quoted_fields(self):
        self.assertEqual(parse(r'\indexentry{k"!p@\emph{a"!b}!sub|see{foo"@bar}}{1}', 1).levels,
                         (("k!p", r"\emph{a!b}"), ("sub", None)))
        self.assertEqual(parse(r'\indexentry{f\"ur}{1}', 1).levels, ((r'f\"ur', None),))

    def test_diagnostic_and_recovery(self):
        bad = analyze((ROOT / "examples/corrections-before.idx").read_text())
        self.assertEqual([(d['line'], d['code']) for d in bad["diagnostics"]],
                         [(2, "syntax"), (3, "range-style"), (4, "range-style"), (5, "orphan-close")])
        self.assertEqual(bad["accepted"], 4)
        self.assertFalse(analyze((ROOT / "examples/corrections-after.idx").read_text())["diagnostics"])

    def test_same_display_different_sort_and_triplet(self):
        text = r"""\indexentry{a@Twin}{9}
\indexentry{b@Twin}{2}
\indexentry{a@Twin!branch!leaf}{4}
"""
        data = analyze(text)
        self.assertEqual(entry(data, "a")["locators"][0]["lines"], [1])
        self.assertEqual(entry(data, "b")["locators"][0]["lines"], [2])
        self.assertEqual(entry(data, "a/branch/leaf")["records"][0]["line"], 3)

    def test_composites_and_unclosed(self):
        data = analyze((ROOT / "evidence/reference/edges.idx").read_text())
        self.assertEqual(entry(data, "compound")["locators"][0]["lines"], [22, 23, 24])
        self.assertEqual(entry(data, "unclosed")["locators"][0]["anchors"], [{"open": 7, "close": None}])
        self.assertIn(r"\emph{2–4}", proof(data))

    def test_saved_report_and_input_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "saved.json"
            source = Path(tmp) / "book.idx"
            source.write_text((ROOT / "examples/book.idx").read_text())
            cmd = [sys.executable, str(ROOT / "galley.py"), str(source), "--json", "-o"]
            subprocess.run(cmd + [str(path)], check=True)
            self.assertEqual(json.loads(path.read_text())["accepted"], 12)
            original = source.read_bytes()
            p = subprocess.run(cmd + [str(source)], capture_output=True)
            self.assertEqual(p.returncode, 2)
            self.assertEqual(source.read_bytes(), original)

    def test_empty_and_bad_locator(self):
        self.assertEqual(analyze(" \n")["entries"], [])
        data = analyze(r"\indexentry{bad}{4?}" + "\n" + r"\indexentry{ok}{8}")
        self.assertEqual(data["accepted"], 1)
        self.assertEqual(data["diagnostics"][0]["line"], 1)


if __name__ == "__main__":
    unittest.main()
