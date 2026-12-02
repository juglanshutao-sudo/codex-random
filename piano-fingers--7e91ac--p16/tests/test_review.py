import json
import os
import tempfile
import unittest
from pathlib import Path
import test_cli
from test_cli import ROOT

class ReviewTests(unittest.TestCase):
    cmd = test_cli.CLITests.cmd
    def test_outputs_cannot_replace_input_including_links(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            inp = folder / "corpus.tsv"
            original = (ROOT / "data/train.tsv").read_bytes()
            for op, arg, data in (("train","--train",original),("evaluate","--test",(ROOT/"data/holdout.tsv").read_bytes()),
                                  ("evaluate","--train",original)):
                inp.write_bytes(data)
                for alias in ("identity","symbolic","hard"):
                    out = inp if alias=="identity" else folder / alias
                    if alias=="symbolic": out.symlink_to(inp)
                    if alias=="hard": os.link(inp,out)
                    res = self.cmd(op, arg, inp, "--output", out)
                    self.assertEqual(res.returncode, 2, (op,alias,res.stderr))
                    self.assertIn("输入",res.stderr)
                    self.assertEqual(inp.read_bytes(),data)
                    if out!=inp: out.unlink()

    def test_exact_references_cannot_inflate_evaluation(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "heldout.tsv"
            original = (ROOT / "data/holdout.tsv").read_text()
            line = original.splitlines()[3].split("\t",1)[1]
            path.write_text(original+"extra\t"+line+"\n")
            res=self.cmd("evaluate","--test",path)
            self.assertEqual(res.returncode,2)
            self.assertIn("extra",res.stderr)
            self.assertIn("hr03",res.stderr)

    def test_multi_reference_passage_equal_weight_and_soft_agreement(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "alternate.tsv"
            path.write_text("id\thand\tnotes\tfingers\n"
                            "a\tR\t60 63 63\t1 3 4\n"
                            "b\tR\t60 63 63\t2 3 3\n"
                            "c\tL\t40 42\t5 4\n")
            result = self.cmd("evaluate","--test",path)
            self.assertEqual(result.returncode,0,result.stderr)
            output=json.loads(result.stdout)
            self.assertIn("passage_agreement",output)
            report=output["passage_agreement"]
            self.assertEqual([report[k] for k in ("distinct_passages","distinct_notes","reference_rows")],[2,5,3])
            rows=output["raw"]
            for method in ("viterbi","greedy","modal"):
                hits=[r["correct"][method] for r in rows]
                expected_mean=(hits[0]+hits[1])/2+hits[2]
                expected_soft=sum(f in pair for f,pair in zip(rows[0]["prediction"][method],
                                                           zip(rows[0]["reference"],rows[1]["reference"])))+hits[2]
                values=report["methods"][method]
                self.assertEqual(values["mean_reference_matches"],expected_mean)
                self.assertEqual(values["best_whole_reference_matches"],max(hits[:2])+hits[2])
                self.assertEqual(values["any_reference_matches"],expected_soft)
