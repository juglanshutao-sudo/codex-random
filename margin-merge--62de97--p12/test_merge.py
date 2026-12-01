from itertools import product
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from merge import NAMES, lines, merge, render


def result(a, l, r, choices=None):
    return render(merge((a, l, r)), choices or {})


class MergeChecks(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual(result("a\nb\n", "b\n", "x\na\nb\n"), ("x\nb\n", 0))
        self.assertEqual(result("a\nb\n", "a\n", "a\nb\nc\n"), ("a\nc\n", 0))
        self.assertEqual(result("a\nb\n", "A\nb\n", "a\nB\n"), ("A\nB\n", 0))
        self.assertEqual(result("a\nb\n", "", "a\nx\nb\n")[1], 1)

    def test_equal_insertions_and_choice(self):
        self.assertEqual(result("", "x", "x"), ("x", 0))
        for side, text in zip(NAMES, ("", "x", "y")):
            self.assertEqual(result("", "x", "y", {"C1": side}), (text, 0))

    def test_lossless_clusters(self):
        # Independent invariant: use reported ranges to slice the original streams.
        alphabet = ["".join(s) for n in range(4) for s in product(("a\n", "b\n"), repeat=n)]
        for triple in product(alphabet, repeat=3):
            m = merge(triple)
            for k, name in enumerate(NAMES):
                src = lines(triple[k])
                pos = 0
                for block in m["blocks"]:
                    i, j = block[name]["lines"]
                    self.assertEqual(i, pos)
                    self.assertEqual(block[name]["text"], "".join(src[i:j]))
                    pos = j
                self.assertEqual(pos, len(src))
            a,l,r = triple
            for condition, expected in [(a == l, r), (a == r, l), (l == r, l)]:
                if condition:
                    self.assertEqual(render(m, {}), (expected, 0))

    def test_line_endings(self):
        self.assertEqual(result("甲\r\n乙", "甲\r\n改", "甲\r\n乙"), ("甲\r\n改", 0))
        marked, n = result("x", ">>>>>>>", "y")
        self.assertEqual(n, 1)
        self.assertTrue(marked.startswith("<<<<<<<< LEFT C1\n"))
        self.assertEqual(result("x", ">>>>>>>", "y", {"C1":"left"}), (">>>>>>>", 0))

    @unittest.skipUnless(shutil.which("git"), "optional Git merge-file reference")
    def test_external_merge(self):
        # git merge-file -p operates on three ordinary files; no worktree/index changes.
        base = "alpha\nbravo\ncharlie\ndelta\necho\n"
        for left, right in [(base.replace("alpha", "ALPHA"), base.replace("echo", "ECHO")),
                            (base.replace("charlie","other"), base.replace("charlie","third")),
                            (base, base + "more"), (base + "more", base + "more")]:
            with tempfile.TemporaryDirectory() as d:
                paths = [Path(d)/n for n in NAMES]
                for p,t in zip(paths,(base,left,right)):
                    p.write_bytes(t.encode())
                g = subprocess.run(["git","merge-file","-p","--diff3",paths[1],paths[0],paths[2]],
                                   capture_output=True)
                out, n = result(base,left,right)
                self.assertEqual(g.returncode, n)
                if n == 0:
                    self.assertEqual(g.stdout, out.encode())

    def test_cli(self):
        app = Path(__file__).with_name("merge.py")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad"
            p.write_bytes(b"a\0b")
            run = subprocess.run([sys.executable,app,p,p,p],capture_output=True)
            self.assertEqual((run.returncode,run.stdout),(2,b""))
            p.write_bytes(b"ok")
            run = subprocess.run([sys.executable,app,p,p,p,"--choose","C2=left"],capture_output=True)
            self.assertEqual((run.returncode,run.stdout),(2,b""))


if __name__ == "__main__":
    unittest.main()
