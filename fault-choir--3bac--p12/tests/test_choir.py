import itertools
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

import choir

ROOT = Path(__file__).resolve().parents[1]


def fixture(name):
    return choir.parse_circuit((ROOT / "examples" / (name + ".bench")).read_text())


def scalar(inputs, gates, outputs, vector, fault):
    """One fault, one vector, recursive Boolean evaluation of the source graph."""
    pins = dict(zip(inputs, [c == "1" for c in vector]))

    def read(net):
        if fault == net + "/0":
            return False
        if fault == net + "/1":
            return True
        if net in pins:
            return pins[net]
        op, wires = gates[net]
        bits = [read(w) for w in wires]
        table = {
            "AND": all(bits), "NAND": not all(bits), "OR": any(bits),
            "NOR": not any(bits), "BUF": bits[0], "NOT": not bits[0],
            "XOR": sum(bits) % 2 == 1, "XNOR": sum(bits) % 2 == 0,
        }
        return table[op]

    return "".join(str(int(read(o))) for o in outputs)


def partition(signatures):
    groups = {}
    for name, sig in signatures.items():
        groups.setdefault(tuple(sig), set()).add(name)
    return {frozenset(group) for group in groups.values()}


def assignments(n):
    return ["".join(t) for t in itertools.product("01", repeat=n)]


class TruthTableTests(unittest.TestCase):
    def test_every_hypothesis_against_scalar_oracle(self):
        rng = random.Random(1097)
        for case in range(48):
            inputs = ["p" + str(i) for i in range(1 + case % 4)]
            nets = inputs.copy()
            gates = {}
            for step in range(6):
                op = sorted(choir.OPERATIONS)[(step+case) % 8]
                arity = 1 if op in {"BUF", "NOT"} else rng.randint(2, 4)
                args = rng.choices(nets, k=arity)
                name = f"g{step}"
                gates[name] = (op, args)
                nets.append(name)
            outputs = ["g5", "g3", inputs[0]]
            lines = [f"INPUT({n})" for n in inputs] + [f"OUTPUT({n})" for n in outputs]
            lines += [f"{n} = {op}({','.join(args)})" for n, (op, args) in gates.items()]
            rng.shuffle(lines)
            circuit = choir.parse_circuit("\n".join(lines))
            vectors = assignments(len(inputs))
            correct = {
                label: [scalar(circuit.inputs, gates, circuit.outputs, v, label) for v in vectors]
                for label in circuit.hypotheses
            }
            # Check every packed response including all vectors omitted by compaction.
            simulator = choir.Simulator(circuit)
            for j, v in enumerate(vectors):
                actual = simulator.responses(v)
                expected = bytes(int(correct[n][j], 2) for n in circuit.hypotheses)
                self.assertEqual(actual, expected, (case, v))
            report = choir.analyze(circuit, [vectors[-1]])
            self.assertEqual(set(map(frozenset, report["final_classes"])), partition(correct))
            for label, row in report["matrix"].items():
                self.assertEqual(row["outputs"], [correct[label][vectors.index(v)]
                                                  for v in report["batch"]])

    def test_reconvergent_stem_and_equivalence(self):
        c = fixture("mux")
        r = choir.analyze(c, ["000"], pair=("s/0", "healthy"))
        self.assertEqual((r["search"]["tested"], r["final_tied_pairs"]), (8, 7))
        self.assertEqual(set(r["pair"]["responses"]), {"0", "1"})
        self.assertTrue(any({"b/0", "right/0", "ns/0"} == set(g) for g in r["final_classes"]))
        self.assertEqual(choir.analyze(c, [], pair=("a/0", "left/0"))["pair"]["status"],
                         "equivalent")
        tie = choir.analyze(c, ["000"], budget=1, pair=("s/0", "healthy"))
        self.assertEqual(tie["pair"]["status"], "unresolved")
        self.assertFalse(tie["search"]["exhaustive"])

    def test_multiple_outputs_and_equal_detection_bits(self):
        r = choir.analyze(fixture("taps"), ["00"], pair=("tapA/1", "tapB/1"))
        self.assertEqual(r["pair"]["responses"], ["10", "01"])
        self.assertEqual(r["matrix"]["tapA/1"]["detection"], r["matrix"]["tapB/1"]["detection"])
        self.assertEqual(r["additional"], ["11"])

    def test_pair_reports_all_pairs_in_manual_mux_dictionary(self):
        c = fixture("mux")
        gates = {"y": ("OR", ["left", "right"]), "left": ("AND", ["s", "a"]),
                 "right": ("AND", ["ns", "b"]), "ns": ("NOT", ["s"])}
        for a, b in itertools.combinations(c.hypotheses, 2):
            def read(v, label):
                return scalar(c.inputs, gates, c.outputs, v, label)
            q = choir.analyze(c, ["000"], pair=(a, b))["pair"]
            if q["status"] == "equivalent":
                self.assertTrue(all(read(v, a) == read(v, b) for v in assignments(3)))
            else:
                v = q["vector"]
                self.assertEqual(q["responses"], [read(v, a), read(v, b)])
                self.assertNotEqual(*q["responses"])

    def test_exact_minimum_via_scalar_subsets(self):
        c = fixture("mux")
        gates = {name: (op, args) for name, op, args in c.gates}
        vectors = assignments(3)
        signatures = {h: [scalar(c.inputs, gates, c.outputs, v, h) for v in vectors]
                      for h in c.hypotheses}
        target = partition(signatures)
        def classes(indices):
            return partition({h: [sig[i] for i in indices] for h, sig in signatures.items()})
        for seed in [[], [0], [2, 5], list(range(8))]:
            rest = sorted(set(range(8)) - set(seed))
            minimal = next(n for n in range(len(rest)+1)
                           if any(classes(seed+list(subset)) == target
                                  for subset in itertools.combinations(rest, n)))
            r = choir.analyze(c, [vectors[i] for i in seed])
            self.assertTrue(r["compaction"]["minimum_additions_proven_in_pool"])
            self.assertEqual(len(r["additional"]), minimal)


class BoundaryTests(unittest.TestCase):
    def test_parse_errors(self):
        bad = ["", "INPUT(a)\nOUTPUT(z)", "INPUT(a)\nOUTPUT(a)\na=NOT(a)",
               "INPUT(a)\nOUTPUT(b)\nb=NOT(c)", "INPUT(a)\nOUTPUT(a)\nb=NOT(c)\nc=NOT(b)",
               "INPUT(a)\nOUTPUT(a)\nOUTPUT(a)", "INPUT(a)\nOUTPUT(a)\nb=AND(a)",
               "INPUT(a)\nOUTPUT(a)\nb=BUF(a,a)", "INPUT(a)\nOUTPUT(a)\nz=DFF(a)",
               "INPUT(a)\nOUTPUT(a)\nz=AND(a,)", "INPUT(a)\nOUTPUT(a)\nz=OR()"]
        for data in bad:
            with self.subTest(data=data), self.assertRaises(choir.DataError):
                choir.parse_circuit(data)

    def test_width_and_limits(self):
        self.assertEqual(choir.patterns("# hi\n10\n 10 # duplicate\n01", 2), ["10", "01"])
        for data in ("2", "0 ", "XX", "abc"):
            with self.assertRaises(choir.DataError):
                choir.patterns(data, 2)
        circuit = choir.parse_circuit("INPUT(x)\nOUTPUT(x)")
        r = choir.analyze(circuit, [], 0)
        self.assertEqual((r["final_ties"], r["final_tied_pairs"]), ("unresolved", 3))
        for budget in (-1, 1025):
            with self.assertRaises(choir.DataError):
                choir.analyze(circuit, [], budget)
        for pair in [("healthy", "healthy"), ("missing/0", "x/1")]:
            with self.assertRaises(choir.DataError):
                choir.analyze(circuit, [], 1, pair)
        self.assertTrue(choir.analyze(circuit, ["1", "0"], 0)["search"]["exhaustive"])
        self.assertEqual(choir.analyze(circuit, ["1"], 1)["search"]["tested"], 1)
        with self.assertRaises(choir.DataError):
            choir.parse_circuit("\n".join([f"INPUT(n{i})" for i in range(17)] + ["OUTPUT(n0)"]))
        with self.assertRaises(choir.DataError):
            choir.patterns("\n".join(assignments(11)), 11)

    def test_bounded_traversal_and_heuristic_cover(self):
        for width in range(1, 8):
            ordered = list(choir.search_order(width, 1))
            self.assertEqual(set(ordered), set(assignments(width)))
            self.assertEqual(len(ordered), 2**width)
            self.assertEqual(ordered[:2], ["0"*width, "1"*width])
        pins = [f"x{i}" for i in range(6)]
        c = choir.parse_circuit("\n".join([f"INPUT({n})" for n in pins] +
                                          [f"OUTPUT({n})" for n in pins]))
        r = choir.analyze(c, [], 24)
        self.assertFalse(r["search"]["exhaustive"])
        self.assertFalse(r["compaction"]["minimum_additions_proven_in_pool"])
        pool = list(choir.search_order(6, 24))[:24]
        full = choir.analyze(c, pool, 0)
        self.assertEqual(set(map(frozenset, r["final_classes"])),
                         set(map(frozenset, full["initial_classes"])))

    def test_maximum_output_word(self):
        pins = [f"x{i}" for i in range(8)]
        c = choir.parse_circuit("\n".join([f"INPUT({p})" for p in pins] +
                                          [f"OUTPUT({p})" for p in pins]))
        self.assertEqual(choir.Simulator(c).responses("11111111")[0], 255)

    def test_export_replay_and_cli_rejection(self):
        cli = [sys.executable, str(ROOT / "choir.py"), str(ROOT / "examples" / "mux.bench")]
        inputs = str(ROOT / "examples" / "seed.vec")
        def invoke(*args, check=True):
            return subprocess.run(cli + list(args), capture_output=True, text=True, check=check)
        original = json.loads(invoke(inputs, "--format", "json").stdout)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "new.vec"
            path.write_text(invoke(inputs, "--format", "vectors").stdout)
            after = json.loads(invoke(str(path), "--budget", "0", "--format", "json").stdout)
            self.assertEqual(after["initial_classes"], original["final_classes"])
            self.assertEqual(after["matrix"], original["matrix"])
            path.write_text("00Z")
            invalid = invoke(str(path), check=False)
            self.assertEqual(invalid.returncode, 2)
            self.assertIn("pattern line 1", invalid.stderr)
            self.assertEqual(invalid.stdout, "")


if __name__ == "__main__":
    unittest.main()
