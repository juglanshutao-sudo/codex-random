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
