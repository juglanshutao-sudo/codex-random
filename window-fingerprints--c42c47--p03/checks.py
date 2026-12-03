"""Focused regressions for token boundaries, collisions, indexing and CLI replay."""
import json
from itertools import product
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from fingerprint import METHODS, aligned, digest, index, match, span_evidence, tokenize, winners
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

    def test_robust_against_explicit_window(self):
        for n in range(8):
            for values in product(range(3), repeat=n):
                for w in range(1, 6):
                    prev = None
                    expected = []
                    for start in range(n-w+1):
                        window = values[start:start+w]
                        smallest = min(window)
                        if prev is None or prev < start or values[prev] != smallest:
                            prev = max(i for i in range(start,start+w) if values[i] == smallest)
                        expected.append(prev)
                    self.assertEqual(list(winners(values,w,retain_ties=True)),expected)

    def test_robust_span_boundaries(self):
        classic = index(["x"] * 12,2,3)
        robust = index(["x"] * 12,2,3,64,"robust")
        self.assertEqual(robust.selected,[2,5,8])
        self.assertEqual(aligned(classic,classic,0,1,4,2),[2])
        result = span_evidence(robust,robust,0,1,4,2)
        self.assertTrue(result["same_gram"])
        self.assertEqual(result["relative_anchors"],[])
        docs = ("ash ash ash ash ink ash","ash ash ink ash ash ash")
        a,b = [index(t.split(),2,3,1,"robust",join_bits=64) for t in docs]
        self.assertEqual(span_evidence(a,b,2,0,4,2),dict(same_selection_value=True,
                         same_join_key=False,same_gram=False,relative_anchors=[]))

    def test_two_widths_nested_count(self):
        for method in METHODS:
            for sb,jb in product((1,4,64),repeat=2):
                a=index("abracadabra",2,3,sb,method,join_bits=jb)
                b=index("badabracada",2,3,sb,method,join_bits=jb)
                self.assertEqual(a.selected,index(a.tokens,2,3,sb,method).selected)
                pairs=[(i,j) for i in a.selected for j in b.selected if a.join_hashes[i]==b.join_hashes[j]]
                good=sum(a.grams[i]==b.grams[j] for i,j in pairs)
                result=match(a,b,counters=True)
                self.assertEqual((result["candidates"],result["verified"],result["false_collisions"]),
                                 (len(pairs),good,len(pairs)-good))
        a=index(["x"]*12,2,3)
        result=match(a,a,counters=True)
        self.assertEqual((result["candidates"],result["group_work"]["gram_lookups_in_shared_buckets"]),(81,1))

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
            self.assertEqual(report,json.loads((ROOT/"evidence/replay-v3.json").read_text()))
            second=subprocess.run(cmd,cwd=ROOT,capture_output=True)
            self.assertEqual(second.returncode,2)
            self.assertEqual(json.loads(out.read_text()),report)
            bad=subprocess.run(cmd[:-2]+["--take","9999"],cwd=ROOT,capture_output=True)
            self.assertEqual(bad.returncode,2)


if __name__=="__main__":
    unittest.main(verbosity=2)
