"""Run with python3 -B -m unittest -v."""
from fractions import Fraction
from itertools import product
from math import prod
import unittest

from packets import Codebook, PacketError, decode, encode, replay


def book_for(weights, width, symbols=None):
    symbols = symbols or list("ABC"[:len(weights)])
    return Codebook({"bits": width, "alphabet": [list(row) for row in zip(symbols, weights)]})


def all_trees(arity, capacity):
    leaves = frozenset((i,) for i in range(arity))
    frontier = {leaves}
    while len(next(iter(frontier))) + arity - 1 <= capacity:
        frontier = {tree.difference([word]).union(word + (i,) for i in range(arity))
                    for tree in frontier for word in tree}
    return frontier


class TestPackets(unittest.TestCase):
    def test_handbook(self):
        book = book_for([3, 1], 2)
        self.assertEqual(book.describe()["expected_phrase_length"], "37/16")
        self.assertEqual(book.describe()["iid_payload_bits_per_symbol"], "32/37")
        self.assertEqual([book.names(w) for w in book.words],
                         [list(s) for s in ("AAA", "AAB", "AB", "B")])
        for s, h in (("", "00000000"), ("A", "0000000100"), ("AAA", "0000000300"),
                     ("AB", "0000000280"), ("BBBBB", "00000005ffc0")):
            self.assertEqual(encode(book, list(s)).hex(), h)
        self.assertEqual(replay(book, encode(book, []))["tunstall"]["frame_bits_per_symbol"], None)

    def test_all_sources(self):
        for weights, width, max_len in (([3, 1], 2, 8), ([4, 2, 1], 3, 5)):
            book = book_for(weights, width)
            self.assertEqual(sum(book.probabilities), 1)
            for length in range(max_len + 1):
                for msg in product(book.symbols, repeat=length):
                    packet = encode(book, list(msg))
                    self.assertEqual(decode(book, packet)[0], list(msg))
                    report = replay(book, packet)
                    self.assertEqual(report["tunstall"]["frame_bytes"], len(packet))
                    self.assertEqual(sum(len(row["source"]) for row in report["phrases"]), length)

    def test_optimum_by_enumeration(self):
        for weights, width, count in (([3, 1], 3, 429), ([2, 2, 1], 3, 12)):
            book = book_for(weights, width)
            trees = all_trees(len(weights), 2 ** width)
            self.assertEqual(len(trees), count)
            probabilities = [Fraction(w, sum(weights)) for w in weights]
            def length(leaves):
                return sum(len(word) * prod(probabilities[i] for i in word) for word in leaves)
            self.assertEqual(book.mean, max(map(length, trees)))

    def test_tie_order(self):
        book = book_for([1, 1, 1], 3, ["last", "first", "中"])
        self.assertEqual([s["prefix"] for s in book.splits], [[], ["last"], ["first"]])
        self.assertEqual(book.describe()["reserved_ids"], [7])

    def test_malformed_frames(self):
        binary = book_for([3, 1], 2)
        ternary = book_for([12, 3, 1], 3)
        cases = [(binary, "0000", "truncated 32-bit"),
                 (binary, "00000001", "truncated phrase"),
                 (binary, "00000001c1", "nonzero alignment"),
                 (binary, "0000000140", "noncanonical final"),
                 (binary, "00000001c000", "extra payload"),
                 (binary, "0000000000", "extra payload"),
                 (ternary, "00000001e0", "reserved phrase")]
        for book, h, reason in cases:
            with self.subTest(h=h), self.assertRaisesRegex(PacketError, reason):
                decode(book, bytes.fromhex(h))

    def test_bad_model_or_source(self):
        for model in ({}, {"bits": 1, "alphabet": [["A", 1], ["A", 2]]},
                      {"bits": 2, "alphabet": [["A", True], ["B", 1]]},
                      {"bits": 1, "alphabet": [["A", 1], ["B", 1], ["C", 1]]}):
            with self.assertRaises(PacketError):
                Codebook(model)
        with self.assertRaisesRegex(PacketError, "source index 1"):
            encode(book_for([3, 1], 2), ["A", "X"])


if __name__ == "__main__":
    unittest.main()
