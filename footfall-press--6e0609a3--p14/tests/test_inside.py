"""Independent exhaustive expansion without consulting a chart or stress prefix."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import unittest

from inside import LineChart

ROOT = Path(__file__).resolve().parents[1]


def enumerate_symbol(source, symbol):
    if symbol in source["lexicon"]:
        for i, word in enumerate(source["lexicon"][symbol]):
            yield [(symbol, i)], word["weight"]
        return
    for option in source["grammar"][symbol]:
        expansions = [list(enumerate_symbol(source, s)) for s in option["symbols"]]
        for children in product(*expansions):
            tokens = []
            weight = option["weight"]
            for child, mass in children:
                tokens.extend(child)
                weight *= mass
            yield tokens, weight


def oracle(source, root, meter, rhyme):
    outcomes = Counter()
    for tokens, weight in enumerate_symbol(source, root):
        words = [source["lexicon"][bank][idx] for bank, idx in tokens]
        if "".join(w["stress"] for w in words) == meter and words[-1].get("rhyme") == rhyme:
            outcomes[tuple(tokens)] += weight
    return outcomes


class InsideTests(unittest.TestCase):
    def test_every_ticket_and_boundary(self):
        source = json.loads((ROOT / "examples/tickets.json").read_text())
        chart = LineChart(source, "line", "01")
        for family, expected_mass in [("ime", 15), ("ell", 42), ("missing", 0)]:
            self.assertEqual(chart.total(family), expected_mass)
            observed = Counter()
            for rank in range(expected_mass):
                words = chart.unrank(family, rank)["words"]
                observed[tuple((w["bank"], w["entry"]) for w in words)] += 1
            self.assertEqual(observed, oracle(source, "line", "01", family))
        for rank, expected in [(0, "a chime"), (11, "a chime"), (12, "in time"), (14, "in time")]:
            self.assertEqual(" ".join(w["text"] for w in chart.unrank("ime", rank)["words"]), expected)
        with self.assertRaises(ValueError):
            chart.unrank("ime", 15)


if __name__ == "__main__":
    unittest.main()
