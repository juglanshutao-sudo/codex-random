"""An independent subsequence-set oracle and workload invariants."""
import itertools
import unittest

from experiment import cases
from lcs import bitvector, dense, match_count, sparse


def subsequences(word):
    return {tuple(word[i] for i in range(len(word)) if mask & (1 << i))
            for mask in range(1 << len(word))}


class LcsTests(unittest.TestCase):
    def test_exhaustive(self):
        words = [w for n in range(5) for w in itertools.product("ab", repeat=n)]
        all_subs = {w: subsequences(w) for w in words}
        for left, right in itertools.product(words, repeat=2):
            expected = max(map(len, all_subs[left] & all_subs[right]))
            for method in (sparse, bitvector, dense):
                self.assertEqual(method(left, right), expected, (method, left, right))

    def test_duplicate_occurrences(self):
        self.assertEqual(sparse("a", "aaaa"), 1)
        for method in (sparse, bitvector, dense):
            self.assertEqual(method("中🙂A中", "🙂中中"), 2)
            self.assertEqual(method(["line"] * 70, ["line"] * 66), 66)

    def test_fixed_density(self):
        groups = set()
        for case in cases():
            left, right, n = case["left"], case["right"], case["n"]
            self.assertEqual(len(left), n)
            self.assertEqual(len(right), n)
            self.assertEqual(match_count(left, right), case["R"])
            groups.add(case["id"])
        self.assertEqual(len(groups), 126)


if __name__ == "__main__":
    unittest.main()
