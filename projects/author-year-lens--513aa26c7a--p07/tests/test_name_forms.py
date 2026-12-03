"""Regression cases for the independently found author-list and initial differences."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_lens import ROOT, make, person, labels
from oracle import reference


class ReviewCases(unittest.TestCase):
    def workflow(self, before, after):
        keys = [item["id"] for item in before]
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            def save(name, data):
                path = folder / (name + ".json")
                path.write_text(json.dumps(data), encoding="utf-8")
                return path
            def run(*args):
                return subprocess.run([sys.executable, "-B", str(ROOT / "lens.py"), *args],
                                      capture_output=True, text=True, check=True).stdout
            source, revised, selected = save("input", before), save("revision", after), save("ids", keys)
            path = folder / "impact.json"
            run("compare", source, revised, selected, "--format", "json", "-o", path)
            self.assertEqual(run("show", path), run("compare", source, revised, selected))
            result = json.loads(path.read_text())
            if shutil.which("pandoc"):
                self.assertEqual(labels(result["before"]), reference(before, keys, "editor"))
                self.assertEqual(labels(result["after"]), reference(after, keys, "editor"))
            return result

    def test_first_actual_extra_author_and_collateral_revision(self):
        authors = [person(n) for n in ("Cole","Park","Singh","Wu","Ray","Fox")]
        before = [make("a", *authors[:3]), make("b", *authors[:6])]
        after = [before[0], make("b", *authors[:3])]
        result = self.workflow(before, after)
        self.assertEqual(labels(result["before"])["b"], "Cole, Park, Singh, Wu, et al. 2021")
        self.assertEqual([r["fields"][0] for r in result["before"]["rounds"]],
                         ["author[1]", "author[2]", "author[3]"])
        self.assertEqual(result["after"]["rounds"][0]["operation"], "year-suffix")
        self.assertEqual([c["edited"] for c in result["changes"]], [[], ["author"]])

    def test_raw_initials_survive_export_and_identical_initials_shorten(self):
        before = [make("a", person("Cole", "J")), make("b", person("Cole", "J."))]
        after = [before[0], make("b", person("Cole", "J"))]
        result = self.workflow(before, after)
        self.assertEqual([r["source"]["author"][0]["given"] for r in result["before"]["rows"]], ["J", "J."])
        self.assertEqual([r["operation"] for r in result["before"]["rounds"]], ["given-initials", "year-suffix"])
        self.assertEqual([r["operation"] for r in result["after"]["rounds"]], ["year-suffix"])
        self.assertEqual([c["after"] for c in result["changes"]], ["Cole 2021a","Cole 2021b"])
        self.assertEqual([c["edited"] for c in result["changes"]], [[], ["author"]])
