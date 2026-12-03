"""Check lectic successors and compare improved mining to a direct definition."""
from random import Random
import unittest
from unittest.mock import patch

import premise_vault as pv


def exhaustive_basis(width, rows):
    universe = (1 << width) - 1
    previous = []
    for candidate in sorted(range(universe + 1), key=int.bit_count):
        closure = universe
        for row in rows:
            if candidate & ~row == 0:
                closure &= row
        if closure == candidate:
            continue
        if all(p & ~candidate or not (c & ~candidate) for p, c in previous):
            previous.append((candidate, closure))
    return sorted((p, c ^ p) for p, c in previous)


class LecticTest(unittest.TestCase):
    def test_arbitrary_horn_successor_matches_integer_search(self):
        rng = Random(1843)
        for width in range(1, 8):
            universe = (1 << width) - 1
            for _ in range(10):
                rules = [(rng.randint(0, universe), rng.randint(0, universe))
                         for _ in range(rng.randrange(12))]
                models = [x for x in range(universe + 1)
                          if all(p & ~x or not (c & ~x) for p, c in rules)]
                for current in range(universe):
                    expected = next(x for x in models if x > current)
                    self.assertEqual(pv.next_candidate(current, width, rules), expected)

    def test_direct_basis_on_mixed_contexts(self):
        rng = Random(60213)
        count = 0
        for width in range(4, 11):
            for size in (0, 1, 3, 7, 19, 37):
                for _ in range(3):
                    rows = [rng.randrange(1 << width) for _ in range(size)]
                    self.assertEqual(pv.canonical_basis(width, rows), exhaustive_basis(width, rows))
                    count += 1
        print(f'{count} seeded contexts (4–10 attributes): all ordered bases match the direct definition')

    def test_visits_in_nested_and_contranominal_contexts(self):
        for width, rows, expected in [
            (16, [(1 << i) - 1 for i in range(17)], 31),
            (11, [2047 ^ (1 << i) for i in range(11)], 2047),
        ]:
            with patch.object(pv, 'context_closure', wraps=pv.context_closure) as calls:
                pv.canonical_basis(width, rows)
            self.assertEqual(calls.call_count, expected)
            print(f'{width} attributes: {calls.call_count}/{2**width-1} proper masks visited')
