import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from multi_matrix import compare_generated, replay_trace
from test_lens import ROOT, labels, lens, make, person, read
from oracle import reference


class ProcessorTests(unittest.TestCase):
    def test_three_versus_two_and_revised_impact(self):
        books, keys = read("group-library"), read("group-cited")
        all_cited = lens.analyze(books, keys, "editor")
        self.assertEqual(replay_trace(all_cited)["a"], "Lee, Jim Roy, Meer 2020")
        self.assertEqual([r["operation"] for r in all_cited["rounds"]],
                         ["add-author", "given-initials", "given-full", "add-author"])
        self.assertEqual(all_cited["processor"]["trace"], "field-projection")
        pair = lens.analyze(books, read("group-pair"), "editor")
        self.assertEqual(replay_trace(pair)["a"], "Lee, Roy, Jan van Meer 2020")
        changes = copy.deepcopy(books)
        changes[2]["author"][2]["family"] = "Lane"
        impact = lens.compare(books, changes, keys, "editor")
        self.assertEqual([r["id"] for r in impact["changes"]], ["c"])

    def test_generated_three_four_book_manuscripts(self):
        rows = list(compare_generated())
        self.assertEqual(len(rows), 672)
        self.assertEqual([r for r in rows if r[2] != r[3]], [])

    def test_actual_render_when_name_projection_cannot_explain_layout(self):
        books = [make("a", person("李", "Jun")), make("b", person("李", "Jim"))]
        report = lens.analyze(books, ["a", "b"], "editor")
        self.assertEqual(report["processor"]["trace"], "style-replay")
        self.assertEqual(replay_trace(report), reference(books, ["a","b"], "editor"))
        self.assertEqual(report["rounds"][0]["operation"], "csl-replay-given")

    def test_distinguish_absent_and_empty_given_and_retain_unresolved_collision(self):
        books = [make("org", {"literal":"Brown"}), make("person", person("Brown", "")),
                 make("amy", person("Brown","Amy")), make("anon")]
        keys = [r["id"] for r in books]
        report = lens.analyze(books, keys, "editor")
        self.assertEqual(replay_trace(report), reference(books, keys, "editor"))
        self.assertEqual(report["remaining_collisions"], [{"label":"Brown 2021","ids":["org","person"]}])

    def test_missing_processor_has_explicit_offline_mode_and_preserves_export(self):
        env = dict(os.environ, PATH="")
        args = [sys.executable, "-B", str(ROOT / "lens.py"), "analyze", "examples/group-library.json",
                "examples/group-cited.json"]
        with tempfile.TemporaryDirectory() as d:
            out = Path(d, "result.json")
            out.write_text("original")
            result = subprocess.run([*args,"-o",str(out)], cwd=ROOT, env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn("--engine local", result.stderr)
            self.assertEqual(out.read_text(), "original")
            result = subprocess.run([*args, "--engine","local","--format","json","-o",str(out)],
                                    cwd=ROOT, env=env, capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(out.read_text())["processor"]["trace"], "unverified-estimate")
            reopened = subprocess.run([sys.executable,"-B","lens.py","show",str(out)], cwd=ROOT, env=env,
                                      capture_output=True, text=True, check=True)
            self.assertIn("未经 citeproc 核对", reopened.stdout)
