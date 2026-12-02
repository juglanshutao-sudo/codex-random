import json
import subprocess
import sys
import unittest

from sheet import Workbook, replay


class WorkbookTests(unittest.TestCase):
    def test_lazy_cycle_reconnects(self):
        w = Workbook({"A1": 0, "B1": "=IF(A1,C1,8)", "C1": "=B1", "D1": "=C1*2"})
        self.assertEqual(w.snapshot()["values"]["D1"], 16)
        self.assertEqual(w.snapshot()["reads"]["B1"], ["A1"])
        trace = w.edit({"A1": 1})
        self.assertEqual(trace["added"], [["B1", "C1"]])
        self.assertEqual(w.snapshot()["values"]["D1"], {"error": "#CYCLE!", "cycle": ["B1","C1","B1"]})
        trace = w.edit({"A1": 0})
        self.assertEqual(trace["removed"], [["B1", "C1"]])
        self.assertEqual(w.snapshot()["values"]["D1"], 16)

    def test_old_branch_pruned_even_when_values_equal(self):
        w = Workbook({"A1":1, "A2":4, "A3":4, "B1":"=IF(A1,A2,A3)", "C1":"=B1+2"})
        self.assertEqual(w.edit({"A1":0})["added"], [["B1","A3"]])
        self.assertEqual(w.edit({"A2":7})["evaluated"], ["A2"])
        self.assertEqual(w.edit({"A2":7})["evaluated"], [])
        self.assertEqual(w.edit({"A3":7})["evaluated"], ["A3","B1","C1"])

    def test_delete_missing_restore_and_left_error(self):
        w = Workbook({"B1":"=A1+Q1"})
        self.assertEqual(w.snapshot()["reads"]["B1"], ["A1"])
        w.edit({"a1":4})
        self.assertEqual(w.snapshot()["values"]["B1"], {"error":"#REF!", "cell":"Q1"})
        w.edit({"Q1":6})
        self.assertEqual(w.snapshot()["values"]["B1"], 10)
        w.edit({"A1":None})
        self.assertEqual(w.snapshot()["reads"]["B1"], ["A1"])
        self.assertNotIn("A1", w.snapshot()["values"])

    def test_atomic_bad_edit(self):
        w = Workbook({"A1": 1, "B1":"=A1"})
        before = w.snapshot()
        with self.assertRaises(ValueError):
            w.edit({"A1":4, "C1":"=IF(A1,1,)"})
        self.assertEqual(before, w.snapshot())
        self.assertEqual(w.edit({"A1":4})["evaluated"], ["A1","B1"])

    def test_grammar_and_errors(self):
        w = Workbook({"A1":"=IF(-2*3+7>=1, 9/-2, X1)", "B1":"=IF(A1<>-4.5,0,1/0)", "C1":"=B1+X1"})
        self.assertEqual(w.snapshot()["values"]["A1"], -4.5)
        self.assertEqual(w.snapshot()["values"]["C1"]["error"], "#DIV/0!")
        self.assertEqual(w.snapshot()["reads"]["C1"], ["B1"])
        for value in ["=IF(1,9)", "=A1+A0", "=2**4", "=1 2", "=A1.foo", True, [], "HELLO"]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                w.edit({"A1":value})

    def test_batch_flip_and_dependency_replacement(self):
        w = Workbook({"A1":0,"A2":1,"B1":"=IF(A1,B2,A2)","B2":"=B1"})
        trace = w.edit({"A1":1,"B2":"=A2+1","A2":4})
        self.assertEqual(w.snapshot()["values"]["B1"],5)
        self.assertEqual(len(set(trace["evaluated"])),len(trace["evaluated"]))
        self.assertEqual(w.snapshot()["reads"]["B1"],["A1","B2"])

    def test_left_operand_recovers_and_begins_reading_right(self):
        w = Workbook({"A1": 0, "D1": "=5/A1+X1", "X1": 3})
        self.assertEqual(w.snapshot()["reads"]["D1"], ["A1"])
        self.assertEqual(w.edit({"X1": 6})["evaluated"], ["X1"])
        self.assertEqual(w.edit({"A1": 2})["added"], [["D1", "X1"]])
        self.assertEqual(w.snapshot()["values"]["D1"], 8.5)

    def test_nested_if_and_duplicate_reads(self):
        w = Workbook({"A1": 1, "A2": 0, "B1": "=IF(A1,IF(A2,X1,A1+A1),C1)"})
        finished = {s["cell"]: s for s in w.initial["steps"]}
        self.assertEqual(finished["B1"]["if_choices"], [True, False])
        self.assertEqual(finished["B1"]["read_order"], ["A1","A2","A1","A1"])
        self.assertEqual(w.snapshot()["reads"]["B1"], ["A1", "A2"])
        self.assertEqual(w.edit({"A2": 1})["added"], [["B1","X1"]])
        self.assertEqual(w.snapshot()["values"]["B1"], {"error": "#REF!", "cell": "X1"})

    def test_numeric_limit_and_unselected_syntax(self):
        w = Workbook({"A1":"=1e308*1e308"})
        self.assertEqual(w.snapshot()["values"]["A1"], {"error": "#NUM!"})
        for v in ["=1e9999", "=IF(0,A0,1)", "=" + "+1" * 111]:
            with self.assertRaises(ValueError):
                w.edit({"A1":v})

    def test_long_chain_without_host_recursion(self):
        cells = {f"A{i}": f"=A{i+1}+1" for i in range(1,2500)}
        cells["A2500"] = 1
        w = Workbook(cells)
        self.assertEqual(w.snapshot()["values"]["A1"],2500)
        self.assertEqual(len(w.edit({"A2500":2})["evaluated"]),2500)
        self.assertEqual(w.snapshot()["values"]["A1"],2501)

    def test_cli_schema_and_replay(self):
        args = [sys.executable, "sheet.py", "-", "--json"]
        payload = {"cells":{"A1":1},"edits":[{"set":{"A1":2},"label":"edit"}]}
        out = subprocess.run(args,input=json.dumps(payload),text=True,capture_output=True)
        self.assertEqual(out.returncode,0,out.stderr)
        self.assertEqual(json.loads(out.stdout),list(replay(payload)))
        for source in ['{"cells":{"A1":1,"A1":2}}','{"cells":{"A1":1,"a1":2}}',
                       '{"cells":{"A1":1},"edits":[{"set":{"Q1":"=A0"}}]}',
                       '{"cels":{}}','[]','{"cells":{"A1":NaN}}']:
            result = subprocess.run(args,input=source,text=True,capture_output=True)
            self.assertEqual(result.returncode,2,source)
            self.assertEqual(result.stdout,"")
            self.assertNotIn("Traceback",result.stderr)


if __name__ == "__main__":
    unittest.main()
