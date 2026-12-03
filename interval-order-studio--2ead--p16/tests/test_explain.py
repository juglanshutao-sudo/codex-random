import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from check import Rejected
from compiler import compile_graph
from graphio import load_json
from studio import explain, query


class ExplainTests(unittest.TestCase):
    def test_obstruction_original_paths(self):
        model = load_json(ROOT / "examples/transitive-obstruction.json")
        cert = compile_graph(model)
        report = explain(model, cert)
        self.assertEqual(report["chain_paths"], [{"chain": ["c", "b"], "direct_path": ["c", "e", "b"]},
                                                 {"chain": ["a", "f"], "direct_path": ["a", "f"]}])
        self.assertEqual(len(report["cross_incomparable"]), 4)
        for a, b in report["cross_incomparable"]:
            self.assertEqual(query(model, a, b)["relation"], "incomparable")
        self.assertEqual(query(model, "b", "c")["direct_path"], ["c", "e", "b"])

    def test_shortest_then_declaration_order(self):
        model = {"events": list("ASZBT"), "edges": [["A", "Z"], ["Z", "B"], ["B", "T"],
                                                   ["A", "B"], ["A", "S"], ["S", "T"]]}
        self.assertEqual(query(model, "A", "T")["direct_path"], list("AST"))
        model["edges"].append(["A", "T"])
        self.assertEqual(query(model, "T", "A")["direct_path"], list("AT"))
        model["edges"].reverse()
        self.assertEqual(query(model, "T", "A")["direct_path"], list("AT"))

    def test_other_certificates(self):
        model = load_json(ROOT / "examples/print-proof.json")
        cert = compile_graph(model)
        self.assertEqual(query(model, "签字确认", "记录湿度")["intersection"], [2, 2])
        self.assertEqual(explain(model, cert)["coordinates_used"], [0, 1, 2])
        cycle = load_json(ROOT / "examples/cycle.json")
        self.assertEqual(set(explain(cycle, compile_graph(cycle))["original_edges"]),
                         set(map(tuple, cycle["edges"])))
        with self.assertRaises(Rejected):
            explain(cycle, cert)

    def test_external_certificate_cli(self):
        model = "examples/transitive-obstruction.json"
        with tempfile.TemporaryDirectory() as tmp:
            certpath = Path(tmp) / "foreign.json"
            # An external producer may choose a different valid obstruction.
            cert = {"kind": "2+2", "schema": 1, "chains": [["d", "f"], ["c", "b"]]}
            certpath.write_text(json.dumps(cert))
            cmd = [sys.executable, "-B", "studio.py", "explain", model, "--certificate", str(certpath)]
            proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            result = json.loads(proc.stdout)
            self.assertEqual(result["certificate"], cert)
            self.assertEqual(result["chain_paths"][0]["direct_path"], ["d", "f"])
            cert["chains"][1].reverse()
            certpath.write_text(json.dumps(cert))
            proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1)
            self.assertFalse(json.loads(proc.stdout)["verified"])
