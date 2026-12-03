import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import lens
from oracle import reference


def read(name):
    return json.loads((ROOT / "examples" / (name + ".json")).read_text())


def make(key, *names, title="", year=2021):
    return {"id": key, "type": "book", "author": list(names),
            "issued": {"date-parts": [[year]]}, "title": title}


def person(family, given=""):
    return {"family": family, "given": given}


def labels(report):
    return {r["id"]: r["final"] for r in report["rows"]}


class InspectionTests(unittest.TestCase):
    def setUp(self):
        self.books, self.keys = read("library"), read("cited")

    def test_group_splits_and_given_names(self):
        result = lens.analyze(self.books, self.keys, "editor")
        self.assertEqual([s["operation"] for s in result["rounds"]],
                         ["given-initials", "given-full", "add-author", "add-author", "year-suffix"])
        self.assertEqual([g["ids"] for g in result["rounds"][0]["after"]],
                         [["cole-ash", "cole-red"], ["cole-tide"]])
        self.assertEqual(labels(result)["cole-tide"], "M. Cole 2020")
        self.assertEqual(labels(result)["patel-old"], "Patel, Wu, et al. 2020")
        self.assertEqual(result["rows"][-1]["warnings"], ["author[0].given missing"])

    def test_revisions_include_unedited_collateral_changes(self):
        result = lens.compare(self.books, read("revised"), self.keys, "editor")
        change = {r["id"]: r for r in result["changes"]}
        self.assertEqual(set(change), {"cole-red", "cole-ash", "patel-fern", "patel-dune", "circle-a", "circle-b"})
        self.assertEqual(change["circle-a"]["after"], "Index Circle 2020b")
        self.assertEqual(change["circle-b"]["edited"], [])
        self.assertEqual(change["patel-dune"]["edited"], ["author"])
        self.assertEqual(change["cole-red"]["after"], "J. Cole 2020b")

    def test_import_selection_permutations_and_unselected(self):
        original = lens.analyze(self.books, self.keys, "editor")
        random.Random(79).shuffle(self.books)
        self.assertEqual(original, lens.analyze(self.books, self.keys, "editor"))
        permuted = lens.analyze(self.books, self.keys[::-1], "editor")
        self.assertEqual(original["rounds"], permuted["rounds"])
        self.assertEqual(labels(original), labels(permuted))
        self.assertEqual([r["id"] for r in permuted["rows"]], self.keys[::-1])
        without_outside = [b for b in self.books if b["id"] != "outside"]
        self.assertEqual(original, lens.analyze(without_outside, self.keys, "editor"))
        self.assertEqual(labels(lens.analyze(self.books, ["cole-red"], "editor")), {"cole-red": "Cole 2020"})

    def test_missing_given_and_literal(self):
        books = [make("org", {"literal": "Brown"}), make("person", {"family": "Brown"}),
                 make("amy", person("Brown", "Amy")), make("anon")]
        report = lens.analyze(books, [b["id"] for b in books], "editor")
        self.assertEqual(labels(report), {"org": "Brown 2021a", "person": "Brown 2021b", "amy": "A. Brown 2021", "anon":"2021"})
        self.assertNotIn("author[0].given missing", report["rows"][0]["warnings"])
        self.assertIn("author[0].given missing", report["rows"][1]["warnings"])
        self.assertIn("author missing", report["rows"][3]["warnings"])

    def test_28_works_use_bibliographic_order(self):
        report = lens.analyze(read("series"), read("series-cited"), "editor")
        ordered = [labels(report)[f"folio-{i:02}"] for i in range(1, 29)]
        self.assertEqual(ordered, ["Lowe 1998" + x for x in "abcdefghijklmnopqrstuvwxyz"] +
                         ["Lowe 1998aa", "Lowe 1998ab"])

    def test_reject_invalid_inputs(self):
        for selection in ([], ["missing"], ["roe", "roe"], [True], "roe"):
            with self.subTest(selection=selection), self.assertRaises(ValueError):
                lens.analyze(self.books, selection, "editor")
        invalid = [make("a", {"literal":"A", "family":"A"}), make("a", person("A", "a.")),
                   make("a", {"family":"Dean","suffix":"Jr."}), make("a", year=True)]
        for row in invalid:
            with self.subTest(row=row), self.assertRaises(ValueError):
                lens.analyze([row], ["a"], "editor")
        with self.assertRaises(ValueError):
            lens.analyze(self.books + self.books[:1], self.keys, "editor")

    def test_cli_export_reopen_error_preserves_artifact(self):
        with tempfile.TemporaryDirectory() as d:
            def run(*args):
                return subprocess.run([sys.executable, "-B", str(ROOT / "lens.py"), *args], cwd=ROOT,
                                      text=True, capture_output=True)
            out = Path(d, "impact.json")
            args = ["compare","examples/library.json","examples/revised.json","examples/cited.json"]
            result = run(*args, "--format","json","-o",str(out))
            self.assertEqual(result.returncode, 0, result.stderr)
            snapshot = out.read_bytes()
            exported = json.loads(snapshot)
            fixture = read("impact")
            for edition in (exported, fixture):
                for state in ("before", "after"):
                    self.assertTrue(edition[state]["processor"].pop("version").startswith("pandoc "))
            self.assertEqual(exported, fixture)
            self.assertEqual(run("show",str(out)).stdout, run(*args).stdout)
            bad = Path(d, "bad.json")
            bad.write_text('["unknown"]')
            result = run("analyze","examples/library.json",str(bad),"-o",str(out))
            self.assertEqual(result.returncode, 2)
            self.assertIn("unknown citation ID", result.stderr)
            self.assertEqual(out.read_bytes(), snapshot)
            self.assertEqual(run("show",str(bad)).returncode, 2)
            self.assertEqual(run("analyze","examples/library.json","examples/cited.json","-o","examples/cited.json").returncode, 2)


@unittest.skipUnless(shutil.which("pandoc"), "Pandoc with citeproc required for independent verification")
class CiteprocTests(unittest.TestCase):
    def test_both_styles_original_revised_and_28(self):
        for name, selection in [("library","cited"),("revised","cited"),("series","series-cited")]:
            for style in ("editor","suffix"):
                rows, keys = read(name), read(selection)
                with self.subTest(library=name, style=style):
                    self.assertEqual(labels(lens.analyze(rows, keys, style)), reference(rows, keys, style))

    def test_name_position_order_and_identical_lists(self):
        a, b = person("Doe","Julia"), person("Doe","June")
        x, y = person("King","Jean"), person("King","James")
        tail = person("Moss")
        books = [make("a",a,x,tail), make("b",a,y,tail), make("c",b,x,tail), make("d",b,x,tail)]
        keys = [b["id"] for b in books]
        self.assertEqual(labels(lens.analyze(books, keys, "editor")), reference(books, keys, "editor"))


if __name__ == "__main__":
    unittest.main()
