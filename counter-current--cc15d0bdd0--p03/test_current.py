import json
import math
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from itertools import product
from pathlib import Path

from counters import MisraGries, SpaceSaving, assess, scores, summarize
from naming import candidates, contrast, trace
from orders import ORDERS, arrange, permutations, validate_bag
from study import EXAMPLES, evaluate, read


class CounterTests(unittest.TestCase):
    def test_short_streams_against_oracle(self):
        for size in range(6):
            for stream in product("ABCD", repeat=size):
                for slots in (1, 2, 4):
                    exact, sketches = summarize(stream, slots)
                    self.assertEqual(exact, Counter(stream))
                    for s in sketches:
                        self.assertLessEqual(len(s.values), slots)
                        for key in "ABCDE":
                            bound = s.bounds(key)
                            self.assertLessEqual(bound.low, exact[key])
                            self.assertGreaterEqual(bound.high, exact[key])
                        for threshold in (0, size // slots, size):
                            evaluated = assess(exact, s, threshold)["reports"]
                            self.assertEqual(evaluated["certified"]["fp"], [])
                            if threshold >= s.absent_ceiling():
                                self.assertEqual(evaluated["possible"]["fn"], [])

    def test_hand_tie_and_cancellation(self):
        exact, (ss, mg) = summarize("BAC", 2)
        self.assertEqual(ss.values, {"B": (1, 0), "C": (2, 1)})
        self.assertEqual(mg.values, {})
        self.assertEqual(mg.decrements, 1)
        self.assertEqual(assess(exact, ss, 1)["reports"]["possible"]["fp"], ["C"])

    def test_exact_when_all_keys_fit(self):
        for stream in ("", "AAAA", "AAAABC", "ABCDE"):
            exact, methods = evaluate(stream, 5, 0)
            for result in methods.values():
                self.assertEqual(result["midpoint_mae"], "0")
                self.assertEqual(result["reports"]["possible"]["tp"], sorted(exact))
        self.assertEqual(scores(dict(tp=[], fp=[], fn=[]))["precision"], None)

    def test_bags_orders_and_number_of_permutations(self):
        bag = read(EXAMPLES / "tiny.json")
        for order in ORDERS:
            seq = list(arrange(bag, order, 13))
            self.assertEqual(Counter(seq), bag)
            self.assertEqual(list(arrange(bag, order, 13)), seq)
        orders = list(permutations(bag))
        expected = math.factorial(10) // math.prod(math.factorial(n) for n in bag.values())
        self.assertEqual(len(set(orders)), expected)
        self.assertEqual(len(orders), expected)
        for bad in ({"x": True}, {"x": 0}, {"": 1}, []):
            with self.assertRaises(ValueError):
                validate_bag(bad)
        for cls in (SpaceSaving, MisraGries):
            with self.assertRaises(ValueError):
                cls(0)

    def test_label_bijection_controls_and_observed_victim(self):
        names = dict(A="Z", B="Y", C="X")
        before, after = ("AABCB", "ZZYXY")
        first = candidates(before, 2, 1)
        second = candidates(after, 2, 1)
        self.assertEqual(first[0], {"B", "C"})
        self.assertEqual(second[0], {"Z", "Y"})
        self.assertEqual(contrast(first[0], second[0], names, {"A", "B"}), (1, 1, 1, -1))
        for left, right in zip(first[1:], second[1:]):
            self.assertEqual(contrast(left, right, names, {"A", "B"}), (0, 0, 0, 0))
        record = trace(before, names, 2, 1)
        self.assertEqual(record["lexical_ties"],
                         [dict(position=5, arrival="Y", minimum=2, tied=["X", "Z"], evicted="X")])
        self.assertEqual(record["possible"], sorted(second[0]))

    def test_replay_integrity_and_unsigned_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, output = (Path(tmp) / n for n in ("source.json", "out.json"))
            archive = read(EXAMPLES.parent / "evidence/tiny-replay.json")
            archive["replay"]["events"].reverse()
            sentinel = "previous report\n"
            output.write_text(sentinel)
            cli = [sys.executable, "-B", str(EXAMPLES.parent / "counter_current.py"),
                   "replay", str(source), "--output", str(output)]
            for document in (archive, dict(**archive["replay"], stream_sha256="bad")):
                source.write_text(json.dumps(document))
                check = subprocess.run(cli, capture_output=True)
                self.assertEqual(check.returncode, 2)
                self.assertIn(b"stream_sha256 mismatch", check.stderr)
                self.assertEqual(check.stdout, b"")
                self.assertEqual(output.read_text(), sentinel)
            source.write_text(json.dumps(archive["replay"]))
            subprocess.run(cli, capture_output=True, check=True)
            self.assertEqual(read(output)["replay"], archive["replay"])

    def test_cli_replay_is_lossless(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = (Path(tmp) / name for name in ("a.json", "b.json"))
            cli = [sys.executable, str(EXAMPLES.parent / "counter_current.py")]
            first = subprocess.run(cli + ["run", "--bag", str(EXAMPLES / "tiny.json"),
                                    "--slots", "2", "--threshold", "2", "--output", str(a)],
                                   capture_output=True, check=True)
            second = subprocess.run(cli + ["replay", str(a), "--output", str(b)],
                                    capture_output=True, check=True)
            self.assertEqual(first.stdout, second.stdout)
            self.assertEqual(a.read_bytes(), b.read_bytes())
            a.write_text(json.dumps({"events": ["A", 2], "slots": 2, "threshold": 0}))
            invalid = subprocess.run(cli + ["replay", str(a)], capture_output=True)
            self.assertEqual(invalid.returncode, 2)
            self.assertIn(b"nonempty strings", invalid.stderr)


if __name__ == "__main__":
    unittest.main()
