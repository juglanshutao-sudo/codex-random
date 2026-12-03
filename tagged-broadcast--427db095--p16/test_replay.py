from pathlib import Path
import random
import subprocess
import sys
import unittest

from machine import Config, parse, simulate
from oracle import sequential


HERE = Path(__file__).resolve().parent


def replay(source, **kw):
    program, initial = parse(source)
    return simulate(program, initial, Config(**kw))


def sample(name):
    return (HERE / "examples" / (name + ".asm")).read_text()


class SchedulerTests(unittest.TestCase):
    def test_replaced_writer_and_distinct_consumers(self):
        r = replay(sample("same-register"))
        self.assertEqual([r["final"][x] for x in ("R1", "R6", "R7")], [9, 10, 7])
        self.assertEqual(r["trace"][2]["owners"]["R1"], "I3")
        self.assertEqual(r["trace"][2]["stations"][1]["args"], ["I1", 4])
        self.assertEqual(r["trace"][7]["bus"], [
            dict(tag="I1", value=6, dst="R1", wrote=False, woke=["I2.A"])])
        self.assertEqual(r["timing"]["I2"]["start"], 9)

    def test_same_cycle_completion(self):
        for width, length in [(1, 5), (2, 4)]:
            r = replay(sample("bus-duel"), mul=2, buses=width)
            self.assertEqual(r["cycles"], length)
            self.assertEqual(r["trace"][2]["finish"], ["I1", "I2"])
            self.assertEqual(r["trace"][3]["eligible"], ["I1", "I2"])
            self.assertEqual([b["tag"] for b in r["trace"][3]["bus"]], ["I1","I2"][:width])
            self.assertEqual(r["results"], {"I1": 6, "I2": 5})

    def test_war_and_double_source(self):
        source = """.init R2 7
.init R3 3
MUL R1, R3, R3
ADD R4, R1, R2
SUB R2, R2, R2
ADD R5, R4, R4"""
        r = replay(source)
        self.assertEqual(r["final"]["R4"], 16)
        self.assertEqual(r["final"]["R5"], 32)
        self.assertEqual(r["final"]["R2"], 0)
        wakes = [b["woke"] for s in r["trace"] for b in s["bus"] if b["tag"] == "I2"]
        self.assertEqual(wakes, [["I4.A", "I4.B"]])

    def test_empty_single_station_int32(self):
        self.assertEqual(replay(".init r0 -8")["cycles"], 0)
        r = replay(".init r0 -2147483648\nsub r0,r1,r0\nadd r0,r0,r0", stations=1)
        self.assertEqual(r["timing"]["I2"]["issue"], r["timing"]["I1"]["write"])
        self.assertEqual(r["trace"][1]["stall"], "I2: add stations full")
        self.assertEqual(r["results"], {"I1": -2147483648, "I2": 0})

    def test_invalid_inputs(self):
        for source in ["LOAD R1, R2, R3", ".init R16 0", ".init R0 1\n.init R0 2",
                       "ADD R1,R2,R3\n.init R0 2", ".init R1 2147483648"]:
            with self.subTest(source=source), self.assertRaises(ValueError):
                parse(source)
        for params in [{"buses":0},{"add":-2},{"stations":0},{"mul":0}]:
            with self.assertRaises(ValueError):
                Config(**params)

    def test_cli_cycle_bounds(self):
        cli = subprocess.run([sys.executable, "-B", str(HERE/"replay.py"),
                              str(HERE/"examples/bus-duel.asm"), "--cycle", "0"],
                             text=True, capture_output=True)
        self.assertEqual(cli.returncode, 2)
        self.assertIn("cycle outside", cli.stderr)

    def test_cli_zero_cycle(self):
        cli = subprocess.run([sys.executable, "-B", str(HERE/"replay.py"),
                              str(HERE/"examples/zero-cycle.asm"), "--cycle", "1"],
                             text=True, capture_output=True)
        self.assertEqual(cli.returncode, 2)
        self.assertIn("program executed zero cycles", cli.stderr)
        self.assertNotIn("1..0", cli.stderr)

    def test_seeded_programs(self):
        rng = random.Random(42716)
        for _ in range(160):
            names = [f"R{i}" for i in range(5)]
            regs = {name: rng.randint(-100000, 100000) for name in names}
            program = [(rng.choice(["ADD","SUB","MUL"]), *rng.choices(names, k=3))
                       for _ in range(rng.randrange(1, 32))]
            config = Config(add=rng.randint(1,3), mul=rng.randint(1,6),
                            stations=rng.randint(1,4), buses=rng.randint(1,2))
            r = simulate(program, regs, config)
            self.assertEqual((r["final"], r["results"]), sequential(program, regs))
            for s in r["trace"]:
                self.assertEqual([b["tag"] for b in s["bus"]], s["eligible"][:config.buses])
                tags = {e["tag"] for e in s["stations"]}
                self.assertLessEqual(set(s["owners"].values()), tags)
                for e in s["stations"]:
                    for a in e["args"]:
                        if isinstance(a, str):
                            self.assertIn(a, tags)
                            self.assertLess(int(a[1:]), int(e["tag"][1:]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
