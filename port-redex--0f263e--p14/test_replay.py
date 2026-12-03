"""Black-box replay tests, including old saved traces and edited claims."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_port_redex import HERE, problem, run


def cli(*args):
    return subprocess.run([sys.executable, "-B", str(HERE/"port_redex.py"), *map(str, args)],
                          text=True, capture_output=True)


def seam():
    return {"agents":{"A":2,"B":2}, "rules":[{"pair":["B","A"],"nodes":{},
            "wires":[["L:2","R:1"],["L:1","R:2"]]}],
            "net":{"nodes":{"one":"A","two":"B"},"interface":["u","v","keep","still"],
            "loops":3,"wires":[["one:0","two:0"],["one:1","two:2"],["one:2","@u"],
                               ["two:1","@v"],["@keep","@still"]]}}


class ReplayTests(unittest.TestCase):
    def check_record(self, record, *opts, command="replay"):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"record.json"
            path.write_text(json.dumps(record))
            return cli(command, path, *opts)

    def good(self, reply):
        self.assertEqual(reply.returncode, 0, reply.stderr)
        return json.loads(reply.stdout)

    def test_self_contained_both_strategies_and_old_traces(self):
        for strategy in ("left","right"):
            record = self.good(run(problem(),"--strategy",strategy))
            replay = self.good(self.check_record(record))
            self.assertEqual(replay["net"],record["net"])
            self.assertEqual(replay["verified_steps"],5)
            self.good(cli("replay", HERE/f"evidence/v1-{strategy}.json", "--input",
                          HERE/"demo/two-sums.json"))
        self.good(cli("replay", HERE/"evidence/v1-limited.json", "--input",
                      HERE/"demo/two-sums.json", "--steps", "1"))

    def test_open_wire_and_circle_edits_replayed_and_tamper_evident(self):
        record = self.good(run(seam()))
        result = self.good(self.check_record(record))
        self.assertEqual(result["net"]["wires"],[["@keep","@still"],["@u","@v"]])
        self.assertEqual(result["net"]["loops"],4)
        for field, change in [("new_loops",0),("new_loops",True),("pair",["one","two"]),
                          ("added_wires",[["@keep","@u"]]),("removed_nodes",{})]:
            tampered = copy.deepcopy(record)
            tampered["trace"][0][field] = change
            reply = self.check_record(tampered)
            self.assertEqual(reply.returncode,2)
            self.assertIn("step 1",reply.stderr)

    def test_stopping_limit_and_invalid_final_claims(self):
        for opts in (("--steps","0"),("--steps","3"),("--nodes","2"),("--steps","5")):
            record = self.good(run(problem(),*opts))
            self.assertEqual(self.good(self.check_record(record))["status"],record["status"])
            for field in ("status","ready","unmatched","steps","net"):
                tampered = {**record, field: "bad"}
                self.assertEqual(self.check_record(tampered).returncode,2)
        rec = self.good(run(problem(),"--steps","1"))
        rec["limits"]["steps"] = 3
        self.assertEqual(self.check_record(rec).returncode,2)

    def test_utf16_rejected_and_canonical_id(self):
        self.assertEqual(json.loads((HERE/"project.json").read_text())["project_id"],
                         "20261202-0f263ef70aef-P14")
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"x.json"
            path.write_bytes(json.dumps(seam()).encode("utf-16"))
            self.assertEqual(cli(path).returncode,2)


if __name__ == "__main__":
    unittest.main()
