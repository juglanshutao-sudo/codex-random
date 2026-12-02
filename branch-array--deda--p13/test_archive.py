import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from array_archive import Archive, Conflict, Error, flatten, merge_roots
from oracle import oracle
from probe import targets

ROOT = Path(__file__).resolve().parent


class ArchiveTests(unittest.TestCase):
    def test_sparse_and_dense(self):
        for name, archive, base, left, right in targets():
            roots = [archive.roots[v] for v in (base, left, right)]
            lean = merge_roots(*roots, archive.size)
            full = merge_roots(*roots, archive.size, prune=False)
            self.assertEqual(lean.conflicts, full.conflicts)
            self.assertEqual(flatten(lean.root), flatten(full.root))
            self.assertEqual(full.visits, 8191)
            if name == "sparse":
                self.assertLess(lean.visits, full.visits / 10)
            if name == "dense":
                self.assertEqual(lean.visits, full.visits)

    def test_random_oracle(self):
        rng = random.Random(49921)
        for n in range(26):
            for _ in range(12):
                b = [rng.randrange(4) for i in range(n)]
                left, right = b.copy(), b.copy()
                a = Archive()
                a.apply(dict(op="init", id="b", values=b))
                for name, arr in [("l", left), ("r", right)]:
                    edits = [[i, rng.randrange(4)] for i in rng.sample(range(n), rng.randrange(n+1))]
                    a.apply(dict(op="edit", id=name, parent="b", changes=edits))
                    for i, val in edits:
                        arr[i] = val
                expected, indices = oracle(b, left, right)
                out = a.preview("b", "l", "r")
                actual = [i for span in out.conflicts for i in range(span["start"], span["stop"])]
                self.assertEqual(actual, indices)
                for i in indices:
                    expected[i] = -99
                a.apply(dict(op="merge", id="m", base="b", left="l", right="r",
                             resolve=[[i, -99] for i in indices]))
                for key, values in zip("blrm", (b, left, right, expected)):
                    self.assertEqual(flatten(a.roots[key]), values)

    def test_history_and_ancestry(self):
        a = Archive()
        a.apply(dict(op="init", id="b", values=[0,0,0,0]))
        a.apply(dict(op="edit", id="l", parent="b", changes=[[0,1]]))
        self.assertIs(a.roots["b"].right, a.roots["l"].right)
        a.apply(dict(op="edit", id="r", parent="b", changes=[[0,2]]))
        with self.assertRaises(Conflict):
            a.apply(dict(op="merge", id="bad", base="b", left="l", right="r", resolve=[]))
        self.assertNotIn("bad", a.roots)
        for name, chosen in [("x",1),("y",2)]:
            a.apply(dict(op="merge", id=name, base="b", left="l",right="r",resolve=[[0,chosen]]))
        self.assertEqual(a.bases("x","y"), ["l","r"])
        for wrong in ["b", "x", "unknown"]:
            with self.assertRaises(Error):
                a.preview(wrong,"x","y")
        a.apply(dict(op="merge",id="z",base="l",left="x",right="y",resolve=[]))
        self.assertEqual(flatten(a.roots["z"]), [2,0,0,0])

    def test_reverts_validation_and_noop(self):
        a = Archive()
        a.apply(dict(op="init",id="b",values=[0]))
        def edit(name,parent,changes):
            a.apply(dict(op="edit",id=name,parent=parent,changes=changes))
        edit("l","b",[[0,1]])
        edit("undo","l",[[0,0]])
        edit("r","b",[[0,2]])
        edit("alias","r",[])
        self.assertIs(a.roots["alias"],a.roots["r"])
        self.assertEqual(flatten(a.preview("b","undo","r").root), [2])
        for changes in [[[0,True]], [[0,1],[0,2]], [[-1,1]], [[1,1]], ["oops"]]:
            with self.assertRaises(Error):
                edit("bad","r",changes)
        with self.assertRaises(Error):
            edit("r","r",[])
        with self.assertRaises(Error):
            a.apply(dict(op="merge",id="bad",base="r",left="r",right="alias",resolve=[[0,0]]))
        self.assertNotIn("bad", a.roots)


class CliTests(unittest.TestCase):
    def call(self,*args):
        return subprocess.run([sys.executable, "-B", str(ROOT/"branch_array.py"), *map(str,args)],
                              text=True,capture_output=True)

    def test_replay_close_reopen_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"a.db"
            file=ROOT/"examples"/"roster.json"
            self.assertEqual(self.call("import",db,file).returncode,0)
            self.assertEqual(json.loads(self.call("show",db,"final").stdout),[2,5,6,7,1,2,4,8])
            exported=json.loads(self.call("export",db).stdout)
            self.assertEqual(exported,json.loads(file.read_text()))
            second=Path(tmp)/"b.db"
            saved=Path(tmp)/"saved.json"
            saved.write_text(json.dumps(exported))
            self.assertEqual(self.call("import",second,saved).returncode,0)
            self.assertEqual(self.call("graph",db).stdout,self.call("graph",second).stdout)
            saved.write_text(json.dumps([dict(op="edit",id="good",parent="final",changes=[]),{}]))
            self.assertNotEqual(self.call("import",db,saved).returncode,0)
            self.assertEqual(self.call("export",db).stdout,self.call("export",second).stdout)
            self.assertEqual(self.call("apply",db,'{"op":"edit","id":"more","parent":"final","changes":[]}').returncode,0)
            self.assertIn("more", self.call("graph",db).stdout)

if __name__ == "__main__":
    unittest.main()
