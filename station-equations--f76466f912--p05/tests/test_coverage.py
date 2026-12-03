import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from alignment import Alignment, decimal, load, station


def includes(row, value, interval):
    lo = station(row["from_station"], interval)
    hi = station(row["to_station"], interval)
    return ((value > lo or value == lo and row["from_included"])
            and (value < hi or value == hi and row["to_included"]))


class CoverageTests(unittest.TestCase):
    def test_missouri_gap_duplicate_and_turn(self):
        route = load(ROOT / "examples/missouri.json")
        ranges = route.coverage()
        self.assertEqual(len(ranges), 6)
        gap, = [r for r in ranges if r["status"] == "gap"]
        self.assertEqual((gap["from_station"], gap["to_station"]), ("186+14.7", "189+50"))
        self.assertFalse(gap["from_included"] or gap["to_included"])
        self.assertEqual(gap["boundary_matches"]["from"][0]["raw"], "150.3")
        turn = next(r for r in ranges if r["from_station"] == r["to_station"] == "189+50")
        self.assertEqual(turn["witnesses"], [{"sections":["S03","S04"],
                         "raw_at_from":"200.3","raw_at_to":"200.3"}])
        self.assertEqual(turn["status"], "unique")
        interval = next(r for r in ranges if r["from_station"] == "185+24.7")
        self.assertEqual((interval["to_station"],interval["from_included"],interval["to_included"]),
                         ("185+60.3", True, True))
        self.assertEqual([item["raw_at_from"] for item in interval["witnesses"]], ["24.7","60.3"])
        self.assertEqual([item["raw_at_to"] for item in interval["witnesses"]], ["60.3","95.9"])

    def test_exactly_one_or_zero_representable_values_in_open_gap(self):
        for jump, expected in [(1, []), (2, [3])]:
            route = Alignment(dict(name="micro", interval=100, unit="m", length=decimal(4),
                                   start="0", direction="inc", equations=[
                                       dict(raw=decimal(2), back=decimal(2), ahead=decimal(2+jump),
                                            direction="inc")]))
            gaps = [r for r in route.coverage() if r["status"] == "gap"]
            uncovered = [i for i in range(8) if any(includes(row,i,100) for row in gaps)]
            self.assertEqual(uncovered, expected)

    def test_whole_route_against_physical_walk(self):
        # Make each raw offset and each readable station an integer micro-unit.
        # Enumerating physical points is a separate oracle from the endpoint sweep.
        rng = random.Random(51)
        for case in range(150):
            n = rng.randint(1, 7)
            widths = [rng.randint(1, 5) for _ in range(n)]
            anchors = [rng.randint(-9, 8) for _ in range(n)]
            signs = [rng.choice([-1, 1]) for _ in range(n)]
            eqs, oracle, raw = [], {}, 0
            for i, (width, anchor, sign) in enumerate(zip(widths, anchors, signs)):
                for step in range(width + 1):
                    marker = anchor + sign * step
                    oracle.setdefault(marker, {}).setdefault(raw + step, []).append(f"S{i+1:02}")
                raw += width
                if i + 1 < n:
                    eqs.append(dict(raw=decimal(raw), back=decimal(anchor+sign*width),
                                    ahead=decimal(anchors[i+1]), direction="inc" if signs[i+1]==1 else "dec"))
            route = Alignment(dict(name="walk", unit="m", interval=1000, length=decimal(raw),
                                   start=decimal(anchors[0]), direction="inc" if signs[0]==1 else "dec",
                                   equations=eqs))
            rows = route.coverage()
            for marker in range(min(oracle), max(oracle) + 1):
                with self.subTest(case=case, marker=marker):
                    hit, = [row for row in rows if includes(row, marker, 1000)]
                    locations = oracle.get(marker, {})
                    self.assertEqual(hit["position_count"], len(locations))
                    self.assertEqual([x["sections"] for x in hit["witnesses"]], list(locations.values()))
                    # Evaluate raw coordinate along each witness using its two reported boundaries.
                    lo, hi = [station(hit[key], 1000) for key in ["from_station", "to_station"]]
                    for witness, expected_raw in zip(hit["witnesses"], locations):
                        a, b = [station(witness[k], 1000) for k in ["raw_at_from", "raw_at_to"]]
                        actual = a if lo == hi else a + (marker-lo)*(b-a)//(hi-lo)
                        self.assertEqual(actual, expected_raw)
