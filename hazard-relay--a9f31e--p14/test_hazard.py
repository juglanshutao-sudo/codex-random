"""Behavioral checks. The dense oracle constructs whole waveforms wire by wire."""
import copy
import itertools
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from hazard import CircuitError, load, parse, simulate

BASE = Path(__file__).resolve().parent
EXAMPLE = BASE / "examples/reconvergent.json"


def cli(*args):
    return subprocess.run([sys.executable, "-B", str(BASE / "hazard.py"), *map(str, args)],
                          capture_output=True, text=True)


def wave(rows, name):
    return [(t, edits[name]) for t, edits in rows.items() if name in edits]


def only_gate(op="BUF", delay=3, mode="inertial"):
    ins = ["a"] if op in ("BUF", "NOT") else ["a", "b"]
    return {"inputs": {"a": 0, "b": 0}, "gates": [
        {"op": op, "out": "y", "in": ins, "delay": delay, "mode": mode}], "stimulus": []}


# This oracle does no event scheduling, invalidation, or work-list traversal.
# Raw gates in generated cases are supplied in dependency order.
def dense(raw, horizon):
    logic = {
        "NOT": lambda v: 1 - v[0], "BUF": lambda v: v[0],
        "AND": min, "NAND": lambda v: 1 - min(v),
        "OR": max, "NOR": lambda v: 1 - max(v),
        "XOR": lambda v: v.count(1) % 2, "XNOR": lambda v: 1 - v.count(1) % 2,
    }
    pre = dict(raw["inputs"])
    initial = dict(pre)
    stim = {s["at"]: s["set"] for s in raw["stimulus"]}
    series = {name: [] for name in initial}
    for t in range(horizon):
        initial.update(stim.get(t, {}))
        for name in initial:
            series[name].append(initial[name])
    for g in raw["gates"]:
        n, ins, d = g["out"], g["in"], g["delay"]
        op = logic[g["op"]]
        pre[n] = op([pre[p] for p in ins])
        want = [op([series[p][t] for p in ins]) for t in range(horizon)]
        source = [pre[n]] * d + want
        output = pre[n]
        samples = []
        for t in range(horizon):
            window = source[t:t+d]
            if not d or g["mode"] == "transport" or len(set(window)) == 1:
                output = source[t]
            samples.append(output)
        series[n] = samples
    return {n: [(t, v) for t, v in enumerate(s) if t == 0 or v != s[t-1]]
            for n, s in series.items()}


class TimingTests(unittest.TestCase):
    def test_hand_computed_reconvergence(self):
        rows = simulate(load(EXAMPLE)).rows
        self.assertEqual(wave(rows, "fast"), [(0, 1), (11, 0), (23, 1)])
        self.assertEqual(wave(rows, "slow"), [(0, 0), (13, 1), (25, 0)])
        self.assertEqual(wave(rows, "out_t"), [(0, 1), (14, 0), (16, 1)])
        self.assertEqual(wave(rows, "out_i"), [(0, 1)])

    def test_deadline_and_cancelled_ticket(self):
        for mode, width in itertools.product(["transport", "inertial"], [1, 2, 3, 4, 5]):
            raw = only_gate(mode=mode)
            raw["stimulus"] = [{"at": 10, "set": {"a": 1}}, {"at": 10+width, "set": {"a": 0}}]
            expected = [(0, 0)]
            if mode == "transport" or width >= 3:
                expected += [(13, 1), (13+width, 0)]
            self.assertEqual(wave(simulate(parse(raw)).rows, "y"), expected)
        raw = only_gate(delay=5)
        raw["stimulus"] = [{"at": t, "set": {"a": v}} for t, v in [(1, 1), (2, 0), (3, 1)]]
        self.assertEqual(wave(simulate(parse(raw)).rows, "y"), [(0, 0), (8, 1)])

    def test_logical_target_unchanged_preserves_deadline(self):
        raw = only_gate("OR", 5)
        raw["stimulus"] = [{"at": 1, "set": {"a": 1}}, {"at": 2, "set": {"b": 1}},
                           {"at": 3, "set": {"a": 0}}]
        self.assertEqual(wave(simulate(parse(raw)).rows, "y"), [(0, 0), (6, 1)])

    def test_simultaneous_zero_fanin_and_time_zero(self):
        raw = only_gate("XOR", delay=2, mode="transport")
        raw["gates"][0]["in"] = ["za", "zb"]
        raw["gates"] += [{"out": n, "in": [p], "op": "BUF", "delay": 0}
                         for n, p in [("za", "a"), ("zb", "b")]]
        raw["stimulus"] = [{"at": 0, "set": {"a": 1}}, {"at": 0, "set": {"b": 1}}]
        rows = simulate(parse(raw)).rows
        self.assertEqual(wave(rows, "za"), [(0, 1)])
        self.assertEqual(wave(rows, "y"), [(0, 0)])
        raw["stimulus"].reverse()
        raw["gates"].reverse()
        self.assertEqual(simulate(parse(raw)).rows, rows)

    def test_all_binary_truth_tables(self):
        expect = dict(AND="0001", NAND="1110", OR="0111", NOR="1000", XOR="0110", XNOR="1001")
        for op, bits in expect.items():
            raw = only_gate(op)
            for pair, result in zip(itertools.product([0, 1], repeat=2), bits):
                raw["inputs"] = dict(zip(["a", "b"], pair))
                self.assertEqual(simulate(parse(raw)).rows[0]["y"], int(result))

    def test_sparse_time_and_deep_unordered_network(self):
        raw = only_gate("NOT", 1)
        raw["gates"] = [{"out": f"g{i}", "op": "NOT", "delay": 1,
                         "in": ["a" if i == 0 else f"g{i-1}"]} for i in reversed(range(1500))]
        raw["stimulus"] = [{"at": 10**12, "set": {"a": 1}}]
        self.assertEqual(wave(simulate(parse(raw)).rows, "g1499"), [(0, 0), (10**12+1500, 1)])

    def test_seeded_differential_and_order(self):
        ops = sorted(["AND", "BUF", "NAND", "NOR", "NOT", "OR", "XNOR", "XOR"])
        for seed in range(160):
            r = random.Random(seed)
            inputs = {name: r.randrange(2) for name in ["a", "b", "c"]}
            names, gates = list(inputs), []
            for i in range(10):
                op = r.choice(ops)
                pins = 1 if op in ("BUF", "NOT") else r.randrange(2, 5)
                output = f"g{i}"
                gates.append(dict(out=output, op=op, delay=r.randrange(5),
                                  mode=r.choice(["inertial", "transport"]),
                                  **{"in": r.choices(names, k=pins)}))
                names.append(output)
            stimulus = [{"at": t, "set": {n: r.randrange(2) for n in r.sample(list(inputs), r.randint(1, 3))}}
                        for t in sorted(r.sample(range(18), 10))]
            raw = dict(inputs=inputs, gates=gates, stimulus=stimulus)
            expected = dense(raw, 18 + 10*4 + 1)
            r.shuffle(gates)
            r.shuffle(stimulus)
            rows = simulate(parse(raw)).rows
            self.assertEqual({n: wave(rows, n) for n in names}, expected, seed)

    def test_invalid_inputs(self):
        for k, v in [("delay", -1), ("delay", True), ("delay", 1.5), ("in", ["missing"]),
                     ("op", "MAGIC"), ("mode", "unknown"), ("out", "a"), ("out", "x y"),
                     ("in", ["y"]), ("in", []), ("op", [])]:
            with self.subTest(k=k, v=v), self.assertRaises(CircuitError):
                raw = only_gate()
                raw["gates"][0][k] = v
                parse(raw)
        raw = only_gate()
        for change in [dict(at=-2, set={"a": 1}), dict(at=1, set={"a": True}),
                       dict(at=1, set={"y": 1}), dict(at=1, set={"a": "1"})]:
            raw["stimulus"] = [change]
            with self.assertRaises(CircuitError):
                parse(raw)
        raw["stimulus"] = [dict(at=1, set={"a": 0}), dict(at=1, set={"a": 1})]
        with self.assertRaisesRegex(CircuitError, "conflicting"):
            parse(raw)
        raw["stimulus"] = []
        raw["gates"] += copy.deepcopy(raw["gates"])
        with self.assertRaisesRegex(CircuitError, "multiple drivers"):
            parse(raw)
        raw["gates"][1].update(out="z", **{"in": ["y"]})
        raw["gates"][0]["in"] = ["z"]
        with self.assertRaisesRegex(CircuitError, "feedback"):
            parse(raw)


class CommandTests(unittest.TestCase):
    def test_cli_export_watch_and_override(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "x.vcd"
            cp = cli(EXAMPLE, "--watch", "out_i", "--delay", "inv=4", "--vcd", out)
            self.assertEqual(cp.returncode, 0, cp.stderr)
            self.assertEqual(cp.stdout.splitlines()[1:], ["      0  out_i=1", "     14  out_i=0", "     18  out_i=1"])
            self.assertIn("$var wire 1 v0 out_i $end", out.read_text())
            self.assertNotIn("out_t", out.read_text())
            cp = cli(EXAMPLE, "--model", "transport", "--watch", "out_i")
            self.assertIn("     16  out_i=1", cp.stdout)

    def test_cli_errors_are_recoverable(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "c.json"
            src.write_bytes(EXAMPLE.read_bytes())
            for options in [("--delay", "z=4"), ("--delay", "fast=-2"), ("--watch", "unknown"),
                            ("--delay", "fast=1", "--delay", "fast=2"), ("--vcd", src)]:
                cp = cli(src, *options)
                self.assertEqual(cp.returncode, 2)
                self.assertNotIn("Traceback", cp.stderr)
            self.assertEqual(src.read_bytes(), EXAMPLE.read_bytes())
            src.write_text('{"inputs": {}, "inputs": {}}')
            self.assertIn("duplicate JSON key", cli(src).stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
