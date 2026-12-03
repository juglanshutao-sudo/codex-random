"""Inspect public replay frames and independently check explained wire paths."""
import json
import tempfile
import unittest
from pathlib import Path

from test_port_redex import HERE, problem, run
from test_replay import cli, seam


class InspectTests(unittest.TestCase):
    def inspect(self, source, *opts, runopts=()):
        with tempfile.TemporaryDirectory() as d:
            record = Path(d)/"saved.json"
            produced = run(source,*runopts)
            self.assertEqual(produced.returncode,0,produced.stderr)
            record.write_text(produced.stdout)
            return cli("inspect",record,*opts)

    def result(self, raw):
        self.assertEqual(raw.returncode,0,raw.stderr)
        return json.loads(raw.stdout)

    def test_seam_paths_and_circle_two_parallel_legs(self):
        view = self.result(self.inspect(seam(),"--at","0","--port","@u"))
        edit = view["next_rewrite"]
        self.assertEqual(edit["pair"],["two","one"])
        self.assertEqual(edit["binding"],{"L":"two","R":"one"})
        paths = edit["paths"]
        ends = [p["endpoints"] for p in paths]
        self.assertEqual(sorted(ends),[[],["@u","@v"]])
        for p in paths:
            legs = p["segments"]
            for first,second in zip(legs,legs[1:]):
                self.assertEqual(first["to"],second["from"])
                self.assertNotEqual(first["via"],second["via"])
            if p["endpoints"]:
                self.assertEqual([legs[0]["from"],legs[-1]["to"]],p["endpoints"])
            else:
                self.assertEqual(legs[0]["from"],legs[-1]["to"])
                self.assertEqual(len(legs),2)
        self.assertEqual(view["probe"]["peer"],"one:2")
        end = self.result(self.inspect(seam(),"--at","1","--port","@u"))
        self.assertEqual(end["probe"]["peer"],"@v")
        self.assertIsNone(end["next_rewrite"])

    def test_decode_partial_then_completed_boundary_and_explain_refusal(self):
        for i in range(6):
            view = self.result(self.inspect(problem(),"--at",str(i)))
            self.assertEqual(view["frame"],i)
            if i==0:
                self.assertEqual(view["outputs"]["a"]["state"],"pending")
            if i==1:
                self.assertEqual(view["outputs"]["a"]["successors"],1)
            if i==5:
                self.assertEqual([view["outputs"][x]["successors"] for x in ("a","b")],[5,2])
                self.assertEqual(view["outputs"]["a"]["state"],"number")
        limited = self.result(self.inspect(problem(),"--at","1",runopts=("--steps","1")))
        self.assertEqual(limited["status"],"step-limit")
        self.assertIsNone(limited["next_rewrite"])
        self.assertGreater(len(limited["ready"]),0)
        self.assertEqual(self.inspect(problem(),"--at","6").returncode,2)
        self.assertEqual(self.inspect(problem(),"--port","@typo").returncode,2)

    def test_explicit_null_original_is_a_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/"input.json"; source.write_text("null")
            r=cli("replay",HERE/"demo/left.receipt.json","--input",source)
            self.assertEqual(r.returncode,2)
            self.assertIn("original input",r.stderr)

    def test_growing_redex_stops_before_oversize_and_missing_rules_replay(self):
        data = {"agents":{"A":0,"B":0,"Z":0}, "rules":[{"pair":["A","B"],
                "nodes":dict.fromkeys("abcd","Z"),"wires":[["a:0","b:0"],["c:0","d:0"]]}],
                "net":{"nodes":{"l":"A","r":"B"},"interface":[],"wires":[["l:0","r:0"]]}}
        for limit, expected in [(3,"node-limit"),(4,"stuck")]:
            result=self.result(self.inspect(data,runopts=("--nodes",str(limit))))
            self.assertEqual(result["status"],expected)
            self.assertEqual(len(result["unmatched"]),0 if limit==3 else 2)

    def test_prefix_checks_later_tamper_and_legacy_text(self):
        rec=json.loads(run(problem()).stdout)
        rec["trace"][-1]["new_loops"] = 300
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"x.json";path.write_text(json.dumps(rec))
            r=cli("inspect",path,"--at","0","--text")
            self.assertEqual(r.returncode,2)
            self.assertIn("step 5",r.stderr)
        text=cli("inspect",HERE/"evidence/v1-left.json","--input",HERE/"demo/two-sums.json",
                 "--at","1","--text")
        self.assertEqual(text.returncode,0,text.stderr)
        self.assertIn("frame 1/5",text.stdout)
        self.assertIn("context",text.stdout)
        self.assertIn("rule",text.stdout)


if __name__ == "__main__":
    unittest.main()
