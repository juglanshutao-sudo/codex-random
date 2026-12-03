"""Brute-force semantic oracle using sets and universally quantified implications."""
import itertools
import unittest

from premise_vault import canonical_basis, derive


def powerset(universe):
    return [frozenset(subset) for size in range(len(universe) + 1)
            for subset in itertools.combinations(universe, size)]


def mask(attributes):
    return sum(1 << index for index in attributes)


class CoreOracle(unittest.TestCase):
    def test_all_three_attribute_contexts(self):
        universe = set(range(3))
        subsets = powerset(universe)
        checked = removed = 0
        for family in powerset(subsets):
            rows = [mask(row) for row in family]
            rules = canonical_basis(3, rows)
            expected_premises = []
            for initial in subsets:  # cardinality order independent of integer order
                extent = [row for row in family if initial <= row]
                closed = universe.intersection(*extent)
                if initial != closed and all(
                    not (prior < initial) or prior_closed <= initial
                    for prior, prior_closed in expected_premises
                ):
                    expected_premises.append((initial, closed))
                reached, _ = derive(mask(initial), rules)
                for target in subsets:
                    valid = all(not initial <= row or target <= row for row in family)
                    self.assertEqual(valid, mask(target) & reached == mask(target))
                    checked += 1
            expected = {(mask(p), mask(c - p)) for p, c in expected_premises}
            self.assertEqual(set(rules), expected)
            for index, (premise, consequence) in enumerate(rules):
                reached, _ = derive(premise, rules[:index] + rules[index + 1:])
                self.assertTrue(consequence & ~reached)
                removed += 1
        self.assertEqual(checked, 16384)
        print(f'256 row families, {checked} quantified implications, {removed} deletion witnesses')

    def test_null_dimensions(self):
        self.assertEqual(canonical_basis(0, []), [])
        self.assertEqual(canonical_basis(0, [0]), [])
        self.assertEqual(canonical_basis(2, []), [(0, 3)])
        self.assertEqual(canonical_basis(2, [0, 1, 2]), [])


if __name__ == '__main__':
    unittest.main()
