import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from fences import counterexample, diagnose
from model import replay

ROOT = Path(__file__).resolve().parent
PICK = {"T0.rax": 0, "T1.rax": 0}


def example(name):
    return json.loads((ROOT / "examples" / (name + ".json")).read_text())


class FenceDiagnosisTests(unittest.TestCase):
    def test_complete_sb_and_minimality_by_replay(self):
        report = diagnose(example("sb"), PICK, 34, 4)
        self.assertEqual(report["minimum"], 2)
        self.assertTrue(report["all_minimum_placements_known"])
        self.assertFalse(report["trial_limit_reached"])
        self.assertEqual([t["status"] for t in report["trials"]], ["survives"]*3 + ["excluded"])
        for index in range(3):
            self.assertEqual(replay(counterexample(report, index))[-1]["registers"], PICK)
        self.assertEqual(report["trials"][3]["fences"], [[0,1], [1,1]])
        with self.assertRaisesRegex(ValueError, "no surviving"):
            counterexample(report, 3)

    def test_state_budget_never_proves_a_false_minimum(self):
        sb = example("sb")
        for limit in (1, 31, 33):
            report = diagnose(sb, PICK, limit, 10)
            self.assertIsNone(report["minimum"])
            self.assertTrue(any(t["status"] == "unknown" for t in report["trials"]))
            if limit == 1:
                self.assertEqual((report["status"], report["best_known"]), ("inconclusive",None))
            else:
                self.assertEqual((report["status"], report["best_known"]),
                                 ("sufficient-found-minimum-unknown",2))
        # A surviving witness still settles this trial even when exploration was cut.
        t = diagnose(sb,PICK,33,1)["trials"][0]
        self.assertEqual((t["exhaustive"],t["status"]), (False,"survives"))

    def test_equal_optima_and_trial_budget(self):
        doc = example("sb")
        doc["memory"]["scratch"] = 0
        doc["threads"][0].insert(1, ["write","scratch",1])
        partial = diagnose(doc, PICK, 1000, 6)
        self.assertEqual((partial["status"],partial["minimum"]), ("minimum-proved",2))
        self.assertTrue(partial["trial_limit_reached"])
        self.assertFalse(partial["all_minimum_placements_known"])
        full = diagnose(doc, PICK, 1000, 7)
        self.assertTrue(full["all_minimum_placements_known"])
        self.assertFalse(full["trial_limit_reached"])
        self.assertEqual([t["fences"] for t in full["trials"] if t["status"] == "excluded"],
                         [[[0,1],[1,1]], [[0,2],[1,1]]])
        self.assertEqual(diagnose(doc, PICK, 1000, 5)["status"], "inconclusive")

    def test_existing_fence_zero_extra_and_unsolvable(self):
        self.assertEqual(diagnose(example("sb-fenced"), PICK, 100, 1)["minimum"], 0)
        one = diagnose(example("sb-one-fence"), PICK, 100, 2)
        self.assertEqual(one["sites"], [[1,1]])
        self.assertEqual(one["minimum"], 1)
        doc = {"memory": {}, "threads": [[]]}
        self.assertEqual(diagnose(doc, {}, 1, 1)["status"], "no-solution")

    def test_extract_checks_modified_and_malformed_trials(self):
        report = diagnose(example("sb"), PICK, 100, 4)
        for field, value in (("fences", [[1,1]]), ("fences", [[False,1]]),
                             ("fences", [[0,1],[0,1]]), ("counterexample", None)):
            changed = copy.deepcopy(report)
            changed["trials"][1][field] = value
            with self.assertRaises(ValueError):
                counterexample(changed, 1)

    def test_public_cli_fence_report_roundtrip(self):
        def run(*args):
            return subprocess.run([sys.executable, "-B", str(ROOT / "litmus.py"), *map(str,args)],
                                  capture_output=True, text=True)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "diagnosis.json"
            r = run("fences", ROOT / "examples/sb.json", "--pick", json.dumps(PICK), "--json")
            self.assertEqual(r.returncode,0, r.stderr)
            out.write_text(r.stdout)
            self.assertEqual(json.loads(r.stdout)["minimum"], 2)
            self.assertEqual(json.loads(run("replay",out,"--trial",1,"--json").stdout)[-1]["registers"],PICK)
            self.assertIn("out of range", run("replay",out,"--trial",-1).stderr)
            self.assertEqual(run("fences",ROOT/"examples/sb.json","--pick",json.dumps(PICK),
                                 "--max-trials",0).returncode,2)
