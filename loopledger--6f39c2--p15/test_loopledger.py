import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

from loopledger import interpret

ROOT = Path(__file__).resolve().parent
SAMPLE = (ROOT / "examples/swatch.k").read_text().splitlines()


class Topology(unittest.TestCase):
    def test_hand_trace_at_each_line(self):
        expected = [
            {}, {}, {}, {"f3":[1]}, {"f3":[1,2]}, {"f3":[1,2], "b1":[3]},
            {"f3":[1,2], "b1":[3]}, {"b1":[3,1,2]}, {"b1":[4]}, {"b1":[4]},
            {"f0":[4]}, {"f0":[4,5]}, {"f0":[6]}, {}
        ]
        for index, beds in enumerate(expected, 1):
            with self.subTest(line=index):
                trace = interpret(SAMPLE, index)
                self.assertIsNone(trace.error)
                self.assertEqual(trace.beds, beds)
        self.assertEqual(trace.loops[4]["parents"], [3, 1, 2])
        self.assertEqual(trace.loops[6]["parents"], [4, 5])
        self.assertEqual(trace.loops[6]["end"], {"line":14, "reason":"drop"})
        self.assertEqual(trace.loops[4]["moves"], [{"line":11, "src":"b1", "dst":"f0"}])
        self.assertEqual(trace.loops[4]["carriers"], ["A","B"])

    def test_machine_report_fixture_and_replay(self):
        trace = interpret(SAMPLE, 11)
        doc = trace.report("f0")
        self.assertEqual(doc["focus"]["held"], [4])
        self.assertEqual([n["id"] for n in doc["focus"]["ancestry"]], [1,2,3,4])
        self.assertIsNone(doc["focus"]["ancestry"][-1]["end"])

    def test_invalid_line_transaction(self):
        prefix = SAMPLE[:8]
        for op, error in [("xfer b1 f4","alignment"), ("xfer b1 b1","same-bed"),
                          ("rack NaN","rack"), ("rack 3 4","arity"), ("knit ? b1 A","direction"),
                          ("drop fs1","needle"), ("tuck - b1 C","carrier"), ("split + f1 b1 A","unsupported")]:
            with self.subTest(op=op):
                t = interpret(prefix + [op, "drop b1"], 10)
                self.assertEqual((t.error["line"], t.error["code"], t.beds), (9, error, {"b1":[3,1,2]}))
                self.assertEqual(t.events, interpret(prefix, 8).events)
                self.assertFalse(any(loop["end"] for loop in t.loops.values()))

    def test_fractional_rack_and_exact_arithmetic(self):
        def run(offset, f, b):
            lines = [";!knitout-2", ";;Carriers: A", "rack "+offset, f"xfer {f} {b}"]
            return interpret(lines, 4)
        self.assertEqual(run(".25", "f0", "b0").error["code"], "alignment")
        self.assertIsNone(run("-1.0", "b-1", "f-2").error)
        self.assertIsNone(run("1"+"0"*33, "f1"+"0"*33, "b0").error)

    def test_carrierless_and_empty_operations(self):
        lines = [";!knitout-2", ";;Carriers: A,B;C", "knit + f-0 A B", "tuck - f0", "knit - f0",
                 "xfer f0 b0", "drop b0"]
        t = interpret(lines, len(lines))
        self.assertIsNone(t.error)
        self.assertEqual(t.beds, {})
        self.assertEqual(t.loops[1]["end"], {"line":5,"reason":"drop"})
        self.assertEqual([n["code"] for n in t.messages], ["knit-on-empty","drop","empty-transfer","empty-drop"])

    def test_history_conservation_against_sparse_individual_oracle(self):
        for seed in [7,31,79]:
            rng = random.Random(seed)
            lines = [";!knitout-2",";;Carriers: A"]
            # The oracle stores a position per token. It never builds stacks.
            position, parents, ends = {}, {}, {}
            rack = 0
            for i in range(180):
                op = rng.choice(["knit","tuck","tuck","drop","xfer","rack"])
                n = (rng.choice("fb"), rng.randint(-2,2))
                name = "%s%d" % n
                ids = sorted(k for k,v in position.items() if v == n)
                if op == "rack":
                    rack = rng.randint(-2,2)
                    lines.append(f"rack {rack}")
                elif op == "xfer":
                    dst = ("b", n[1]-rack) if n[0]=="f" else ("f", n[1]+rack)
                    lines.append(f"xfer {name} %s%d" % dst)
                    for ident in ids:
                        position[ident] = dst
                else:
                    if op == "drop":
                        lines.append("drop "+name)
                    else:
                        lines.append(op+" + "+name+" A")
                        ident = len(parents)+1
                        parents[ident] = set(ids) if op == "knit" else set()
                        position[ident] = n
                    if op in ("drop","knit"):
                        for previous in ids:
                            position.pop(previous)
                            ends[previous] = (len(lines), op)
            t = interpret(lines, len(lines))
            self.assertIsNone(t.error)
            self.assertEqual({k:set(v["parents"]) for k,v in t.loops.items()}, parents)
            self.assertEqual({k:(v["end"]["line"],v["end"]["reason"]) for k,v in t.loops.items() if v["end"]}, ends)
            self.assertEqual({k:n for n,ids in t.beds.items() for k in ids},
                             {k:"%s%d"%v for k,v in position.items()})

    def test_cli_errors_and_prefix(self):
        def cli(data, *args):
            return subprocess.run([sys.executable,"-B",str(ROOT/"loopledger.py"),"-",*args],
                                  input=data, capture_output=True)
        bad = (ROOT/"examples/misaligned.k").read_bytes()
        p = cli(bad)
        self.assertEqual(p.returncode, 1)
        self.assertEqual(json.loads(p.stdout)["error"]["line"],5)
        p = cli(bad, "--at","4","--needle","f3")
        self.assertEqual(p.returncode,0)
        self.assertEqual(json.loads(p.stdout)["focus"]["held"], [1])
        self.assertEqual(cli(bad,"--at","99").returncode, 2)
        self.assertEqual(cli(b"\xff").returncode, 2)
        self.assertEqual(cli(b"").returncode, 1)

    def test_examples_are_actual_cli_output(self):
        for fname, args in [("swatch-ledger",["swatch.k"]), ("f0-line11",["swatch.k","--needle","f0","--at","11"]),
                            ("misaligned-error",["misaligned.k"])]:
            run = subprocess.run([sys.executable,"-B",str(ROOT/"loopledger.py"),str(ROOT/"examples"/args[0]),*args[1:]],
                                 capture_output=True)
            self.assertEqual(run.stdout,(ROOT/"examples"/(fname+".json")).read_bytes())


if __name__ == "__main__":
    unittest.main()
