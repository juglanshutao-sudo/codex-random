"""Focused regressions for token boundaries, collisions, indexing and CLI replay."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from fingerprint import METHODS, aligned, digest, index, match, tokenize
from probe import run

ROOT = Path(__file__).resolve().parent


class Checks(unittest.TestCase):
    def test_hand_tokens(self):
        self.assertEqual(tokenize("CAFÉ cafe\u0301 Ａ!见灯。"),("café","café","ａ","!","见","灯","。"))
        self.assertNotEqual(digest(("ab","c"),64),digest(("a","bc"),64))

    def test_short_and_exact_window(self):
        self.assertEqual(index("abcdef",4,5).selected,[])
        self.assertEqual(index("abcdef",4,3).windows,index("abcdef",4,3).selected)
        self.assertEqual(index((),2,3).selected,[])

    def test_group_count(self):
        for method in METHODS:
            a=index("mississippi",2,2,2,method)
            b=index("mississipi",2,2,2,method)
            reported=match(a,b,2)
            candidates=[(u,v) for u in a.selected for v in b.selected if a.hashes[u]==b.hashes[v]]
            verified=sum(a.grams[u]==b.grams[v] for u,v in candidates)
            self.assertEqual((len(candidates),verified),(reported["candidates"],reported["verified"]))
            self.assertTrue(all(a.grams[u]==b.grams[v]==gram for u,v,gram in reported["examples"]))

    def test_fixed_phase(self):
        a=index(tuple("xyabcdefgx"),2,3,64,"periodic")
        b=index(tuple("xabcdefgyx"),2,3,64,"periodic")
        self.assertEqual(aligned(a,b,2,1,7,2),[])

    def test_probe_replay(self):
        self.assertEqual(json.loads(json.dumps(run())),json.loads((ROOT/"evidence/probe.json").read_text()))

    def test_cli_replay_and_existing_file(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)/"report.json"
            cmd=[sys.executable,str(ROOT/"ledger.py"),"examples/left.txt","examples/right.txt",
                 "--passage","examples/passage.txt","--take","7","--at","3","6","--json",str(out)]
            first=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,check=True)
            report=json.loads(out.read_text())
            self.assertEqual(json.loads(first.stdout),report["summary"])
            self.assertEqual(report,json.loads((ROOT/"evidence/injection.json").read_text()))
            second=subprocess.run(cmd,cwd=ROOT,capture_output=True)
            self.assertEqual(second.returncode,2)
            self.assertEqual(json.loads(out.read_text()),report)
            bad=subprocess.run(cmd[:-2]+["--take","9999"],cwd=ROOT,capture_output=True)
            self.assertEqual(bad.returncode,2)


if __name__=="__main__":
    unittest.main(verbosity=2)
