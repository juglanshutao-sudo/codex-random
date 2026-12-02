import json
import random
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from check import Oracle
from delta import View
from records import from_csv, load, save, tables

ROOT = Path(__file__).resolve().parent


def row(side, key, val, w):
    return {"side": side, "key": key, "value": val, "weight": w}


def run(*args, stdin=None):
    return subprocess.run([sys.executable, str(ROOT/"choir.py"), *map(str,args)],
                          input=stdin, capture_output=True, text=True)


class Checks(unittest.TestCase):
    def test_both_sides_and_invalid_transaction(self):
        v = View()
        v.commit([row("left","k","x",2), row("right","k","y",3)])
        joined, groups = v.commit([row("left","k","x",-1), row("right","k","y",-2)])
        self.assertEqual(joined, {("k","x","y"):-5})
        self.assertEqual(groups, {"x":-5})
        before = tables(v)
        with self.assertRaises(ValueError):
            v.commit([row("left","k","z",99), row("right","k","y",-6)])
        self.assertEqual(before, tables(v))
        self.assertEqual(v.join, {("k","x","y"):1})
        self.assertEqual(v.by_left, {"x":1})

    def test_random_transactions_against_expanded_rows(self):
        rng = random.Random(8501)
        v = View()
        flat = {"left": [], "right": []}
        for _ in range(400):
            changes = []
            prior = Counter(v.join)
            for i in range(rng.randrange(1, 10)):
                side = rng.choice(list(flat))
                base = flat[side]
                if base and rng.random() < .52:
                    pair = base.pop(rng.randrange(len(base)))
                    delta = -1
                else:
                    pair = (rng.choice("abc"), rng.choice("xyz"))
                    base.append(pair)
                    delta = 1
                changes.append(row(side,*pair,delta))
            rng.shuffle(changes)
            outputs, _ = v.commit(changes)
            exact = Counter((k,x,y) for k,x in flat["left"] for j,y in flat["right"] if k == j)
            self.assertEqual(dict(v.join), dict(exact))
            self.assertEqual(dict(v.by_left), dict(Counter(x for (_,x,_), n in exact.items() for _ in range(n))))
            exact.subtract(prior)
            self.assertEqual(dict(outputs), {k:n for k,n in exact.items() if n})

    def test_noop_order_and_unbounded_weights(self):
        v = View()
        n = 10**60
        self.assertEqual(v.commit([row("left","","🐦",-2),row("left","","🐦",2)]), ({},{}))
        v.commit([row("left","", "🐦",n), row("right","", "",n)])
        self.assertEqual(v.by_left["🐦"], n*n)

    def test_oracle_detects_wrong_emitted_delta(self):
        v = View()
        check = Oracle(v)
        changes = [row("left","k","a",1),row("right","k","b",1)]
        joined, groups = v.commit(changes)
        with self.assertRaises(ArithmeticError):
            check.verify(changes, v, {}, groups)

    def test_invalid_csv_and_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"state"
            p.write_text("side,key,value,count\nleft,k,v,0\n")
            with self.assertRaises(ValueError):
                from_csv(p)
            save(p, View(), 3)
            raw = json.loads(p.read_text())
            raw["seq"] += 1
            p.write_text(json.dumps(raw))
            with self.assertRaisesRegex(ValueError,"SHA-256"):
                load(p)

    def test_replay_stop_restore_and_cli_errors(self):
        with tempfile.TemporaryDirectory() as d:
            snap = Path(d)/"checkpoint"
            arguments = ["replay", ROOT/"examples/festival.jsonl", "--base",ROOT/"examples/festival.csv",
                         "--verify","--json","--checkpoint",snap]
            one = run(*arguments)
            self.assertEqual(one.returncode,0,one.stderr)
            end = snap.read_bytes()
            observed = [json.loads(s) for s in one.stdout.splitlines()]
            self.assertEqual(observed[0]["group_delta"],[["学生票",4]])
            self.assertEqual(observed[1]["group_delta"],[])
            self.assertEqual(observed[2]["group_delta"],[["学生票",-4]])
            first = run(*arguments,"--through","2")
            self.assertEqual(first.returncode,0,first.stderr)
            saved = snap.read_bytes()
            lines = (ROOT/"examples/festival.jsonl").read_text().splitlines()
            invalid = [lines[2], '{"seq":4,"changes":[{"side":"left","key":"海港","value":"学生票","weight":-99}]}']
            tail_args = ["replay","-","--resume",snap,"--checkpoint",snap,"--json","--verify"]
            err = run(*tail_args,stdin="\n".join(invalid))
            self.assertEqual(err.returncode,2)
            self.assertIn("第 2 行", err.stderr)
            self.assertEqual(saved,snap.read_bytes())
            for bad in (lines[1], '{"seq":3,"seq":3,"changes":[]}', '{"seq":3,"changes":"oops"}',
                        '{"seq":3,"changes":[{"side":"left","key":"k","value":"v","weight":true}]}'):
                self.assertEqual(run(*tail_args, stdin=bad).returncode,2)
            good = run(*tail_args,stdin="\n".join(lines[2:]))
            self.assertEqual(good.returncode,0,good.stderr)
            self.assertEqual(end, snap.read_bytes())
            self.assertEqual(first.stdout+good.stdout,one.stdout)
            inspection = run("inspect",snap,"--json")
            self.assertEqual(inspection.returncode,0,inspection.stderr)
            self.assertEqual(json.loads(inspection.stdout)["groups"], [["全票",1],["学生票",2]])


if __name__ == "__main__":
    unittest.main()
