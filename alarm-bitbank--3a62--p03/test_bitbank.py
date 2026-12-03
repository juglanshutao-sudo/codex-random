import json
from fractions import Fraction as F
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from bitbank import Model, POLICIES, experiment, kernel, propagate, read_input


HERE = Path(__file__).resolve().parent


def stream_oracle(policy):
    """Decode every full bit tape for a separate four-clock, eighth-grid circuit."""
    n = 4
    length = 12 if policy == "ideal" else 8
    counts = [0] * 6
    for tape in range(1 << length):
        x, hit, offset, high_slots = 0, 5, 0, 2
        for t, impulse in enumerate([5, 7, -3, 9], 1):
            target8 = min(24, max(-32, 4 * x + impulse))
            if policy == "ideal":
                b = 3
            elif policy == "uniform":
                b = 2
            elif policy == "alternating":
                b = (1, 3, 1, 3)[t - 1]
            else:
                force_high = high_slots > n - t
                buy = high_slots > 0 and abs(target8 - 8) <= 8
                b = 3 if force_high or buy else 1
                high_slots -= int(b == 3)
            word = (tape >> offset) & ((1 << b) - 1)
            offset += b
            base, remainder = divmod(target8, 8)
            x = base + int(word < (remainder >> (3 - b)))
            if x >= 1 and hit == 5:
                hit = t
        assert offset == length
        counts[hit] += 1
    return [F(count, 1 << length) for count in counts]


class Checks(unittest.TestCase):
    def test_short_tapes(self):
        model = Model(3, F(1, 2), 8, 0, 1)
        for policy in POLICIES:
            with self.subTest(policy=policy):
                pmf = propagate(model, [5, 7, -3, 9], policy)["pmf"]
                self.assertEqual(pmf, stream_oracle(policy))

    def test_known_answer(self):
        model = Model(4, F(1), 8, 0, 1)
        self.assertEqual(propagate(model, [3, 3], "ideal")["cdf"][-1], F(39, 64))
        self.assertEqual(propagate(model, [3, 3], "uniform")["cdf"][-1], F(7, 16))

    def test_exact_boundaries_and_recross(self):
        for p in POLICIES:
            for first, pulse, hit in [(2,[0]*8,0),(0,[0]*8,9),(0,[99,-99]*4,1)]:
                model = Model(3, F(1), 1, first, 1)
                run = propagate(model, pulse, p)
                self.assertEqual(run["pmf"][hit], 1)
                self.assertEqual(sum(run["pmf"]), 1)
                if p != "ideal":
                    self.assertEqual(run["ledger"][-1]["cumulative_min"], 16)
                    self.assertEqual(run["ledger"][-1]["cumulative_max"], 16)
        self.assertEqual(kernel(F(-1, 8), 2), ((-1, F(1, 4)), (0, F(3, 4))))

    def test_sample_witnesses_and_budgets(self):
        data = experiment(*read_input(HERE / "examples/pulses.json"))
        for runs in data["records"].values():
            for p in POLICIES[1:]:
                run = runs[p]
                self.assertEqual(sum(run["pmf"]), 1)
                self.assertEqual(sorted(run["cdf"]), run["cdf"])
                for row in run["ledger"]:
                    self.assertEqual(sum(row["bits_probability"].values()), 1)
                self.assertEqual(run["ledger"][-1]["cumulative_min"], 16)
                self.assertEqual(run["ledger"][-1]["cumulative_max"], 16)
                clock = run["earliest_peak_clock"]
                witness = run["witness"]
                if witness:
                    self.assertEqual(witness["all_prefix_signed_sum"],
                                     run["cdf"][clock] - runs["ideal"]["cdf"][clock])
        self.assertTrue(any(len(row["bits_probability"]) > 1
                            for runs in data["records"].values()
                            for row in runs["adaptive"]["ledger"]))

    def test_invalid_files(self):
        sample = json.loads((HERE / "examples/pulses.json").read_text())
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.json"
            for key, value in [("width",1), ("retention","1/0"), ("pulse_divisor",0),
                               ("initial",8), ("threshold",-9), ("traces", {}),
                               ("traces", {"x":[1]}), ("traces", {"x":[True]*8})]:
                with self.subTest(key=key, value=value):
                    path.write_text(json.dumps(dict(sample, **{key:value})))
                    with self.assertRaises(ValueError):
                        read_input(path)


if __name__ == "__main__":
    unittest.main()
