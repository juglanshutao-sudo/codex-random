import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENTRY = ROOT / "blade_ledger.py"


def run_sheet(metric, steps, *args):
    sheet = json.dumps({"signature": metric, "steps": steps})
    return subprocess.run([sys.executable, "-B", ENTRY, "-", *args], input=sheet,
                          text=True, capture_output=True)


def value(name, expr):
    return {"id": name, "value": expr}


def op(name, method, *operands):
    return {"id": name, "op": method, "args": list(operands)}


class WorksheetTests(unittest.TestCase):
    def output(self, metric, steps, *args):
        proc = run_sheet(metric, steps, "--json", "--verify", *args)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)["steps"]

    def test_null_direction_remains_in_wedge(self):
        rows = self.output([-1,0], [value("x", "e2"), value("y","e1"),
            op("nil","gp","x","x"), op("oriented","wedge","x","y")],"--trace")
        self.assertEqual([row["result"] for row in rows[-2:]], ["0","-e1^e2"])
        self.assertEqual(rows[-2]["ledger"][0]["metric"], [[2,0]])
        self.assertEqual(rows[-1]["ledger"][0]["swaps"], 1)

    def test_vector_square_exposes_scalar_and_cancelled_blade(self):
        row = self.output([1,1], [value("a","3/2*e1 + 2*e2"), op("sq","gp","a","a")],"--trace")[-1]
        self.assertEqual(row["result"], "25/4")
        self.assertEqual(row["balances"]["e1^e2"], {"positive":"3","negative":"-3","net":"0"})
        self.assertEqual(len(row["ledger"]), 4)

    def test_reverse_and_trivector(self):
        row = self.output([0,-1,1], [value("a","2 - 3/4*e1^e2^e3"), op("r","reverse","a")])[-1]
        self.assertEqual(row["result"], "2 + 3/4*e1^e2^e3")
        self.assertEqual(row["verified"], True)

    def test_rational_rotor_sandwich(self):
        rows = self.output([1,1], [value("R","3/5 - 4/5*e1^e2"), value("x","e1"),
            op("Rrev","reverse","R"), op("left","gp","R","x"), op("rotated","gp","left","Rrev")])
        self.assertEqual(rows[-1]["result"], "-7/25*e1 + 24/25*e2")

    def test_invalid_documents(self):
        for sig, steps in [
            ([True], [value("x","e1")]), ([1], [value("x","1/0")]),
            ([1], [value("x","e2")]), ([1,1], [value("x","e2^e1")]),
            ([1], [value("x","e1^e1")]), ([1], [value("x","1"),value("x","2")]),
            ([1], [op("x","reverse","unknown")]), ([1], [value("x","1 2")]),
            ([1], [value("x","e1 +")]), ([1], [op("x","wedge","a")])]:
            with self.subTest(sig=sig,steps=steps):
                proc = run_sheet(sig,steps)
                self.assertEqual(proc.returncode, 2, proc)
                self.assertNotIn("Traceback", proc.stderr)

    def test_ambiguous_json_keys_diagnosed_at_input(self):
        docs = [
            ('{"signature":[1],"signature":[-1],"steps":[{"id":"a","value":"e1"}]}', "signature"),
            ('{"signature":[1],"steps":[{"id":"a","value":"1","value":"2"}]}', "value"),
            ('{"signature":[1],"steps":[{"id":"a","value":"e1"},{"id":"b","op":"gp",'
             '"args":["a","a"],"args":["a","a"]}]}', "args"),
        ]
        for data, duplicate in docs:
            with self.subTest(field=duplicate):
                proc = subprocess.run([sys.executable,"-B",ENTRY,"-"], input=data,
                                      text=True,capture_output=True)
                self.assertEqual(proc.returncode,2,proc.stdout)
                self.assertIn("duplicate",proc.stderr)
                self.assertIn(duplicate,proc.stderr)
                self.assertEqual(proc.stdout,"")

    def test_verifies_512_dimensional_calculation_with_sparse_matrix_columns(self):
        metric = [1]*512
        metric[510] = -1
        steps = [value("x","e2^e511 + 1/3*e512"), op("sq","gp","x","x")]
        proc = run_sheet(metric,steps,"--json","--verify")
        self.assertEqual(proc.returncode,0,proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["steps"][-1]["result"], "10/9 + 2/3*e2^e511^e512")
        self.assertLessEqual(report["matrix_check"]["generator_columns"],6)

    def test_literal_reductions_keep_original_columns_and_signed_balance(self):
        row = self.output([1], [value("a"," 2*e1 - e1 + 1/2 - 1/2 ")],"--trace")[0]
        self.assertEqual(row["result"],"e1")
        self.assertEqual([t["column"] for t in row["input_terms"]],[2,7,12,18])
        self.assertEqual([t["contribution"] for t in row["input_terms"]],["2","-1","1/2","-1/2"])
        self.assertEqual(row["balances"]["1"]["net"],"0")

    def test_projective_intersection_finite_ideal_and_incidence(self):
        proc = subprocess.run([sys.executable,"-B",ENTRY,ROOT/"examples"/"intersection.json",
                               "--json","--verify"],text=True,capture_output=True)
        self.assertEqual(proc.returncode,0,proc.stderr)
        results = {r["id"]:r["result"] for r in json.loads(proc.stdout)["steps"]}
        self.assertEqual(results["point"],"e1^e2 - 3*e1^e3 + 2*e2^e3")
        self.assertEqual(results["incidence"],"0")
        self.assertEqual(results["offset"],"e1^e2^e3")
        self.assertEqual(results["ideal"],"-2*e1^e3")

    def test_scalar_algebra_and_exact_large_denominator(self):
        rows = self.output([], [value("a","1/10000000000000003"),value("b","3"),
                                op("c","wedge","a","b")])
        self.assertEqual(rows[-1]["result"], "3/10000000000000003")

    def test_text_groups_results_and_trace(self):
        proc = run_sheet([1,1],[value("a","e1 + e2"),op("q","gp","a","a")],"--trace")
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertIn("q = 2",proc.stdout)
        self.assertIn("e1^e2: 1 + (-1) = 0",proc.stdout)

    def test_repeated_literal_terms_coalesce(self):
        rows = self.output([1], [value("a","2*e1 - e1 + 1/2 - 1/2")])
        self.assertEqual(rows[0]["result"],"e1")


if __name__ == "__main__":
    unittest.main()
