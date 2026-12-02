import itertools
import unittest

from tableau import InvalidInput, certificate, forward, reverse


def growth_oracle(word, letters):
    """Integer-matrix growth local rule, axes = word position and alphabet.

    Vertex partitions depend on north, west, northwest and the cell entry.
    There is no insertion or bump-path code in this oracle.
    """
    def southeast(nw, north, west, entry):
        carry = entry
        result = []
        for i in range(max(len(north), len(west)) + 1):
            a = north[i] if i < len(north) else 0
            b = west[i] if i < len(west) else 0
            diagonal = nw[i] if i < len(nw) else 0
            result.append(max(a, b) + carry)
            carry = min(a, b) - diagonal
        return [x for x in result if x]

    north = [[] for _ in range(len(letters)+1)]
    by_time = [[]]
    for symbol in word:
        south = [[]]
        for j, value in enumerate(letters, 1):
            south.append(southeast(north[j-1], north[j], south[-1], int(symbol == value)))
        north = south
        by_time.append(north[-1])

    def fill(chain, labels):
        rows = [[] for _ in chain[-1]]
        for before, after, value in zip(chain, chain[1:], labels):
            for i, new in enumerate(after):
                old = before[i] if i < len(before) else 0
                rows[i].extend([value] * (new-old))
        return rows

    return fill(north, letters), fill(by_time, range(1, len(word)+1))


def partitions(n, ceiling):
    if n == 0:
        yield ()
    for first in range(min(n, ceiling), 0, -1):
        for rest in partitions(n-first, first):
            yield (first,) + rest


def fillings(shape, standard):
    """Enumerate legal fillings cell by cell, independently of either RSK direction."""
    rows = [[None] * width for width in shape]
    cells = [(r, c) for r, row in enumerate(rows) for c in range(len(row))]
    choices = range(1, len(cells)+1) if standard else range(1, 4)

    def place(i, used):
        if i == len(cells):
            yield [row[:] for row in rows]
            return
        r, c = cells[i]
        for value in choices:
            if standard and value in used:
                continue
            if r and value <= rows[r-1][c]:
                continue
            if c and value < rows[r][c-1]:
                continue
            rows[r][c] = value
            yield from place(i+1, used | {value})
    yield from place(0, set())


class Correspondence(unittest.TestCase):
    def test_all_ternary_words_against_growth_oracle(self):
        for n in range(8):
            for letters in itertools.product(range(1, 4), repeat=n):
                word = list(letters)
                pair = forward(word)
                self.assertEqual(pair, growth_oracle(word, (1, 2, 3)), word)
                self.assertEqual(reverse(*pair), word)
                proof = certificate(word, *pair)
                for key, predicate in (("weakly_increasing_positions", lambda a, b: a <= b),
                                       ("strictly_decreasing_positions", lambda a, b: a > b)):
                    positions = proof[key]
                    symbols = [word[i-1] for i in positions]
                    self.assertEqual(positions, sorted(set(positions)))
                    self.assertTrue(all(map(predicate, symbols, symbols[1:])))
                self.assertEqual(len(proof["growth_cells"]), n)

    def test_all_pairs_small_partitions(self):
        for n in range(6):
            count = 0
            for shape in partitions(n, n):
                for p in fillings(shape, False):
                    for q in fillings(shape, True):
                        self.assertEqual(forward(reverse(p, q)), (p, q))
                        count += 1
            self.assertEqual(count, 3 ** n)

    def test_published_magma_two_recordings(self):
        a = [4, 7, 2, 8, 4, 9, 2]
        b = [7, 4, 2, 4, 2, 8, 9]
        pa, qa = forward(a)
        pb, qb = forward(b)
        self.assertEqual(pa, pb)
        self.assertEqual(qa, [[1, 2, 4, 6], [3, 5], [7]])
        self.assertEqual(qb, [[1, 4, 6, 7], [2, 5], [3]])

    def test_traces_are_pointwise_inverses(self):
        for word in ([], [9, 9, 9], [0, -1, 3, 1, -2, 1, -3, 1], list("邮袋邮")):
            fwd, rev = [], []
            pair = forward(word, lambda e, *_: fwd.append(e))
            self.assertEqual(reverse(*pair, lambda e, *_: rev.append(e)), word)
            for a, b in zip(fwd, reversed(rev)):
                self.assertEqual(a["symbol"], b["symbol"])
                self.assertEqual(a["corner"], b["corner"])
                self.assertEqual(a["step"], b["step"])
                self.assertEqual(a["route"], [[r, c, y, x] for r, c, x, y in reversed(b["route"])])

    def test_bad_inputs(self):
        pairs = [
            ([[1]], []), ([[2, 1]], [[1, 2]]), ([[1], [1]], [[1], [2]]),
            ([[1, 1]], [[1, 1]]), ([[1]], [[2]]), ([[1, 2]], [[2, 1]]),
            ([[1], [2]], [[2], [1]]), ([[1], [2, 2]], [[1], [2, 3]]),
            ([[]], [[]]), ([[True]], [[1]]), ([[1]], [[True]]),
            ([[2, "a"]], [[1, 2]]), ([[0]], [None]), (None, []),
        ]
        for p, q in pairs:
            with self.subTest(pair=(p, q)), self.assertRaises(InvalidInput):
                reverse(p, q)
        for word in ("AB", [1.5], [None], [[]], [False], [1, "1"], ["\udfff"]):
            with self.subTest(word=word), self.assertRaises(InvalidInput):
                forward(word)
