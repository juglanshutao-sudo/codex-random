import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ProvenanceTests(unittest.TestCase):
    def test_partial_graph_identifies_its_source_without_witnesses(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "model.rv"
            graphs = []
            for text in ("A: !x\nB: ?x", "A: !x ?y\nB: ?x", "A:  !x # send\n\n B: ?x"):
                source.write_text(text, encoding="utf-8")
                run = subprocess.run([sys.executable, str(ROOT / "rendeztrace.py"), "analyze",
                                      str(source), "--json", "--limit", "1"], capture_output=True, text=True)
                self.assertEqual(run.returncode, 3, run.stderr)
                graph = json.loads(run.stdout)
                self.assertTrue(all(w is None for w in graph["witnesses"].values()))
                graphs.append(graph)
            first, revised, reformatted = graphs
            self.assertNotEqual(first["program"], revised["program"])
            self.assertEqual(first, reformatted)
            self.assertEqual({**first, "program": revised["program"]}, revised)
            result = subprocess.check_output([sys.executable, str(ROOT / "rendeztrace.py"), "witness",
                                              str(source), "complete"], text=True)
            self.assertEqual(first["program"], json.loads(result)["program"])
