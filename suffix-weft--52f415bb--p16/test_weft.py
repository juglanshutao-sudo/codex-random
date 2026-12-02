import contextlib
import copy
import io
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from checker import verify
from formats import check_table, read_json
from probe import binary_triples, shortest_seen
from solver import BudgetExceeded, solve
from weft import main

ROOT = Path(__file__).resolve().parent


def named(words):
    return {str(i): word for i, word in enumerate(words)}


class WeftTests(unittest.TestCase):
    def test_bounded_oracle_and_global_proofs(self):
        counts = Counter()
        for words in binary_triples():
            table = named(words)
            proof, _ = solve(table)
            verify(table, proof)
            oracle = shortest_seen(words, 12)
            if oracle is None:
                self.assertEqual(proof["verdict"], "unique", words)
            else:
                self.assertEqual(len(proof["stream"]), len(oracle), words)
            counts[proof["verdict"]] += 1
        self.assertEqual(counts, {"ambiguous": 118, "unique": 246})

    def test_duplicate_words_and_empty_word(self):
        for terms, length in ((["long", "long", "a", "aa"], 2),
                              (["猫", "猫"], 1), (["", "猫"], 0),
                              (["a", "", ""], 0)):
            table = named(terms)
            proof, _ = solve(table)
            self.assertEqual(verify(table, proof), "ambiguous")
            self.assertEqual(len(proof["stream"]), length)

    def test_empty_table_unicode_and_single_word(self):
        for words in ([], ["0"], ["é", "e\u0301"], ["🌾", "🌾猫"]):
            table = named(words)
            proof, _ = solve(table)
            self.assertEqual(verify(table, proof), "unique")

    def test_external_examples(self):
        for words, length in ((["0", "01", "011"], None),
                              (["01", "1", "2", "210"], 4),
                              (["ab", "abba", "bab"], 7)):
            table = named(words)
            proof, _ = solve(table)
            verify(table, proof)
            got = len(proof["stream"]) if "stream" in proof else None
            self.assertEqual(got, length)

    def test_closed_set_and_forged_lower_bound(self):
        table = named(["0", "01", "11"])
        proof, _ = solve(table)
        self.assertEqual(proof["closed_residuals"], ["1"])
        proof["closed_residuals"].clear()
        with self.assertRaises(ValueError):
            verify(table, proof)
        table = named(["0", "010", "101"])
        proof, _ = solve(table)
        for key, replacement in [("stream", "bad"),
                                 ("parses", [proof["parses"][0]] * 2),
                                 ("lower_than_witness", {}),
                                 ("lower_than_witness", {"0": False})]:
            bad = copy.deepcopy(proof)
            bad[key] = replacement
            with self.assertRaises(ValueError):
                verify(table, bad)
        longer = copy.deepcopy(proof)
        longer["stream"] += "0"
        for message in longer["parses"]:
            message.append("0")
        with self.assertRaises(ValueError):
            verify(table, longer)
        swapped = dict(table)
        swapped["0"], swapped["1"] = table["1"], table["0"]
        with self.assertRaises(ValueError):
            verify(swapped, proof)

    def test_budget_and_input(self):
        with self.assertRaises(BudgetExceeded):
            solve(named(["1", "10", "11"]), 0)
        for bad in ({}, [None], [{"id": "", "word": ""}],
                    [{"id": "a", "word": "0"}, {"id": "a", "word": "1"}],
                    [{"id": "a", "word": 1}], [{"id": "a", "word": "\ud800"}]):
            with self.assertRaises(ValueError):
                check_table(bad)

    def test_cli_roundtrip_and_recovery(self):
        table = ROOT / "examples/fado.json"
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            out = Path(folder) / "proof.json"
            def cli(*args):
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    return main([str(arg) for arg in args])
            self.assertEqual(cli("analyze", table, out), 0)
            saved = out.read_bytes()
            self.assertEqual(cli("verify", table, out), 0)
            self.assertEqual(cli("analyze", table, out, "--limit", 1), 3)
            self.assertEqual(out.read_bytes(), saved)
            out.write_text('{"a":1,"a":2}')
            with self.assertRaises(ValueError):
                read_json(out)
            self.assertEqual(cli("verify", table, out), 2)
            self.assertEqual(cli("analyze", table, out), 0)
            self.assertEqual(cli("verify", table, out), 0)
            self.assertEqual(cli("analyze", table, table), 2)
            self.assertEqual(json.loads(saved)["stream"], "abbabab")


if __name__ == "__main__":
    unittest.main(verbosity=2)
