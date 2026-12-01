import csv
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from cell_oracle import oracle
from freefield import FAMILIES, POLICIES, Request, generate, load_trace, replay, summarize, write_trace

ROOT = Path(__file__).resolve().parent


def fixture(name):
    with (ROOT / "examples" / name).open(newline="") as stream:
        return load_trace(stream)


class Placement(unittest.TestCase):
    def test_opposite_winners_and_independent_free(self):
        for file, cap, winner in [("preserve-large.csv", 11, "best"),
                                  ("preserve-neighbor.csv", 14, "first")]:
            trace = fixture(file)
            for policy in POLICIES:
                with self.subTest(file=file, policy=policy):
                    events = list(replay(trace, cap, policy))
                    self.assertEqual(events, list(oracle(trace, cap, policy)))
                    target = [e.status for e in events if e.id == "Y"]
                    self.assertEqual(target, ["placed", "released"] if policy == winner
                                     else ["fragmentation", "ignored"])
                    if cap == 11:
                        self.assertEqual([e.status for e in events if e.id == "Z"],
                                         ["capacity", "ignored"])

    def test_earliest_tie_and_two_sided_merge(self):
        trace = [Request("a",0,1,2), Request("g",0,2,1), Request("b",0,1,2),
                 Request("x",1,2,1), Request("all",2,3,5)]
        for p in POLICIES:
            events = list(replay(trace, 5, p))
            self.assertEqual([(e.id, e.address) for e in events if e.action == "alloc"][-2:],
                             [("x", 0), ("all", 0)])
            self.assertEqual(events, list(oracle(trace, 5, p)))

    def test_generated_events_against_cells(self):
        for family in FAMILIES:
            for seed in range(8):
                trace = generate(family, seed, 90)
                for capacity in (1, 27, 64):
                    for policy in POLICIES:
                        with self.subTest(family=family, seed=seed, cap=capacity, policy=policy):
                            self.assertEqual(list(replay(trace, capacity, policy)),
                                             list(oracle(trace, capacity, policy)))

    def test_empty_and_over_capacity(self):
        self.assertEqual(list(replay([], 2, "best")), [])
        stats = summarize(replay([Request("x", 0, 1, 3)], 2, "first"))
        self.assertEqual((stats["capacity"], stats["ignored"], stats["fragmentation"]), (1, 1, 0))

    def test_csv_errors_and_roundtrip(self):
        header = "id,arrival,departure,size\n"
        for body in ("x,0,0,1", "x,-1,2,1", "x,0,1,0", ",0,2,1", "x,0,2,1\nx,3,4,1",
                     "x,0,3,x", "x,1,2,3,4", '"unterminated'):
            with self.subTest(body=body), self.assertRaises((ValueError, csv.Error)):
                load_trace(io.StringIO(header + body))
        with self.assertRaises(ValueError):
            load_trace(io.StringIO("other\n"))
        original = [Request("id,with commas", 2, 4, 5), Request("earlier", 0, 2, 5)]
        stream = io.StringIO()
        write_trace(original, stream)
        self.assertEqual(load_trace(io.StringIO(stream.getvalue())), original)
        self.assertEqual([e.status for e in replay(original, 5, "first")],
                         ["placed", "released", "placed", "released"])

    def test_cli_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.csv"
            bad.write_text("id,arrival,departure,size\nX,0,2,-4\n")
            process = subprocess.run([sys.executable, str(ROOT / "freefield.py"), "replay",
                                      str(bad), "--capacity", "2"], capture_output=True, text=True)
        self.assertEqual(process.returncode, 2)
        self.assertIn("line 2", process.stderr)
        self.assertEqual(process.stdout, "")


if __name__ == "__main__":
    unittest.main()
