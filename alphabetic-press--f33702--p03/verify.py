"""Offline checks. Returns nonzero on the first failed invariant or changed artifact."""
import filecmp
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from frames import book_for, decode, encode, inspect_book
from oracle import depth_vectors, exhaustive
from prefix import METHODS, codes_for, weighted_cost
from study import run_study

ROOT = Path(__file__).resolve().parent


class Contracts(unittest.TestCase):
    def test_ordered_oracle(self):
        self.assertEqual(exhaustive(), 1092)

    def test_free_oracle(self):
        # For every shape, the rearrangement inequality pairs heavy leaves with short lengths.
        for n in range(1, 7):
            shapes = {tuple(sorted(d)) for d in depth_vectors(n)}
            for weights in product((1, 2, 4), repeat=n):
                ranked = sorted(weights, reverse=True)
                optimum = min(sum(w*d for w,d in zip(ranked, ds)) for ds in shapes)
                self.assertEqual(weighted_cost(weights, codes_for(weights, "huffman")), optimum)

    def test_ordered_optimisation_matches_full_search_and_skips_splits(self):
        from prefix import interval_solution
        for weights in list(product((1, 2, 4), repeat=5)) + [tuple(range(1, 65))]:
            slim, visits = interval_solution(weights)
            full, all_visits = interval_solution(weights, bounded=False)
            self.assertEqual(slim, full)
            self.assertLessEqual(visits, all_visits)
            if len(weights) == 64:
                self.assertLess(10 * visits, all_visits)

    def test_codebook_method_is_audited(self):
        table = list(zip("abcd", [2, 1, 1, 3]))
        book = book_for([list(e) for e in table], "greedy")
        with self.assertRaisesRegex(ValueError, "method"):
            inspect_book({**book, "method":"optimal"})

    def test_bad_weights(self):
        for data in ([], [["z",0]], [["a",-1]], [["a",True]], [["a",1.2]],
                     [["x",3],["x",4]], [[[],1]], [["",1]], [[1,8]], [["q"]]):
            with self.subTest(data=data), self.assertRaises(ValueError):
                book_for(data, "optimal")

    def test_singleton(self):
        for method in METHODS:
            book = book_for([["q", 1]], method)
            for message in ([], ["q"], ["q"] * 13):
                frame = encode(book, message)
                self.assertEqual(frame["bits"], "")
                self.assertEqual(decode(book, frame), message)
                with self.assertRaises(ValueError):
                    decode(book, {**frame, "bits":"0"})

    def test_boundary_and_message_errors(self):
        book = book_for([["a",99],["b",3],["c",2]], "optimal")
        frame = encode(book, ["c", "a"])
        for change in ({"bits":"1"}, {"bits":"x"}, {"bits":frame["bits"]+"0"},
                       {"count":True}, {"count":-1}, {"book_sha256":"0"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                decode(book, {**frame, **change})
        with self.assertRaises(ValueError):
            encode(book, ["unknown"])
        bad = {**book, "entries":[["a",99,"0"],["b",3,"01"],["c",2,"1"]]}
        with self.assertRaises(ValueError):
            inspect_book(bad)

    def test_file_workflow(self):
        def cli(*args):
            raw = subprocess.check_output([sys.executable, ROOT/"press.py", *args], cwd=ROOT)
            return json.loads(raw)
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            book = cli("book", "examples/weights.json")
            self.assertEqual(book, json.loads((ROOT/"examples/book.json").read_text()))
            (tmp/"book").write_text(json.dumps(book))
            frame = cli("encode", tmp/"book", "examples/tokens.json")
            self.assertEqual(frame, json.loads((ROOT/"examples/frame.json").read_text()))
            (tmp/"frame").write_text(json.dumps(frame))
            self.assertEqual(cli("decode", tmp/"book", tmp/"frame"),
                             json.loads((ROOT/"examples/tokens.json").read_text()))
            self.assertEqual(cli("compare", "examples/weights.json")["order_penalty_bits"], 10)
            (tmp/"bad").write_text("[")
            bad = subprocess.run([sys.executable, ROOT/"press.py", "compare", tmp/"bad"],
                                 capture_output=True)
            self.assertEqual(bad.returncode, 2)
            self.assertEqual(bad.stdout, b"")

    def test_study(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            self.assertEqual(run_study(tmp)["trial_rows"], 288)
            for name in ("trials.csv", "summary.json", "witness.json"):
                self.assertTrue(filecmp.cmp(tmp/name, ROOT/"evidence"/name, shallow=False), name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
