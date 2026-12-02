import csv
from hashlib import sha256
import itertools
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from automata import EDGE, HEADER, STATE, Index, encode, minimal, trie, word_file
from oracle import audit
from study import corpus, run

ROOT = Path(__file__).resolve().parent


def cli(*args):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run([sys.executable, ROOT / "lexicon.py", *args],
                          env=env, capture_output=True, text=True)


class LexiconTests(unittest.TestCase):
    def test_all_128_languages(self):
        keys = [b"", b"a", b"b", b"aa", b"ab", b"ba", b"bb"]
        queries = [bytes(t) for size in range(4) for t in itertools.product(b"ab", repeat=size)]
        for bits in range(1 << len(keys)):
            words = sorted(key for i, key in enumerate(keys) if bits & (1 << i))
            for name, builder in (("trie", trie), ("dfa", minimal)):
                with self.subTest(bits=bits, builder=name):
                    index = Index(encode(builder(words)))
                    self.assertEqual(audit(index, words, name == "dfa"), len(words))
                    self.assertEqual(list(index.language()), words)
                    for key in queries:
                        self.assertEqual(index.contains(key), key in words)

    def test_duplicate_and_prefix_words(self):
        words = [b"", b"", b"a", b"a", b"ab", b"ab", b"aba", b"abba", b"baa"]
        for builder in (minimal, trie):
            self.assertEqual(encode(builder(words)), encode(builder(sorted(set(words)))))
        self.assertEqual(audit(Index(encode(minimal(words))), words, True), 6)

    def test_empty_dictionary_and_empty_word_differ(self):
        empty = Index(encode(minimal([])))
        epsilon = Index(encode(minimal([b""])))
        self.assertFalse(empty.contains(b""))
        self.assertTrue(epsilon.contains(b""))
        self.assertEqual(empty.edge_count, epsilon.edge_count)

    def test_oracle_detects_wrong_language_and_missing_merge(self):
        graph = Index(encode(trie([b"ax", b"bx"])))
        with self.assertRaisesRegex(ValueError, "right languages"):
            audit(graph, [b"ax", b"bx"], True)
        with self.assertRaisesRegex(ValueError, "different language"):
            audit(graph, [b"ax", b"by"], False)

    def test_maximum_byte_degree_and_long_path(self):
        keys = [bytes([i]) for i in range(256)]
        self.assertEqual(audit(Index(encode(minimal(keys))), keys, True), 256)
        long = b"x" * 3000
        for builder in (minimal, trie):
            graph = Index(encode(builder([long, long + b"y"])))
            self.assertTrue(graph.contains(long))
            self.assertEqual(list(graph.language()), [long, long + b"y"])

    def test_file_rules(self):
        with TemporaryDirectory() as d:
            p = Path(d) / "words"
            p.write_bytes(b"\r\n abc\r\nabc \n\x00x\nlast")
            self.assertEqual(list(word_file(p)), [b"", b" abc", b"abc ", b"\x00x", b"last"])
            p.write_bytes(b"")
            self.assertEqual(list(word_file(p)), [])
            p.write_bytes(b"a\n\xff\n")
            with self.assertRaisesRegex(ValueError, "line 2"):
                list(word_file(p))
            for builder in (minimal, trie):
                with self.assertRaisesRegex(ValueError, "line 2"):
                    builder([b"z", b"a"])

    def test_serialized_validation(self):
        blob = encode(minimal([b"a", b"b"]))
        start = HEADER.size + 2 * STATE.size
        bad_cycle = bytearray(blob)
        EDGE.pack_into(bad_cycle, start, ord("a"), 1)
        duplicate = bytearray(blob)
        EDGE.pack_into(duplicate, start + EDGE.size, ord("a"), 0)
        unreachable = HEADER.pack(b"LXR1", 2, 0) + STATE.pack(1, 0, 0) * 2
        for bad in (blob[:-1], blob + b"!", b"X" + blob[1:], b"", bad_cycle, duplicate, unreachable):
            with self.assertRaises(ValueError):
                Index(bad)

    def test_cli_roundtrip_and_failed_build(self):
        with TemporaryDirectory() as d:
            output = Path(d) / "pair"
            words = ROOT / "examples/words.txt"
            self.assertEqual(cli("build", words, output).returncode, 0)
            for name in ("trie", "dfa"):
                target = output / (name + ".lxr")
                self.assertEqual(target.read_bytes(), (ROOT / "examples/index" / target.name).read_bytes())
                self.assertEqual(cli("query", target, ROOT / "examples/queries.txt").returncode, 0)
            self.assertEqual(cli("audit", output / "dfa.lxr", words, "--minimal").returncode, 0)
            self.assertNotEqual(cli("build", words, output).returncode, 0)
            bad = Path(d) / "bad"
            bad.write_bytes(b"z\na\n")
            new = Path(d) / "new"
            self.assertIn("line 2", cli("build", bad, new).stderr)
            self.assertFalse(new.exists())
            demo = cli("demo")
            self.assertEqual(demo.returncode, 0)
            self.assertEqual(demo.stdout, (ROOT / "examples/demo.txt").read_text())

    def test_generator_and_saved_measurements(self):
        generation = cli("generate", "--seed", "2", "--stems", "13", "--slots", "2",
                         "--families", "4", "--shuffle", "34", "--density", "spread")
        self.assertEqual(generation.returncode, 0)
        self.assertEqual(len(generation.stdout.splitlines()), 26)
        with self.assertRaises(ValueError):
            corpus(stems=2, families=3)
        with (ROOT / "evidence/conditions.csv").open() as f:
            recorded = list(csv.DictReader(f))
        repeated = [{k: str(v) for k, v in row.items()} for row in run()]
        self.assertEqual(recorded, repeated)
        self.assertEqual(len(repeated), 30)
        self.assertEqual(len({r['corpus_sha256'] for r in repeated}), 30)
        data = cli("generate").stdout.encode("utf-8")
        self.assertEqual(sha256(data).hexdigest(), repeated[0]["corpus_sha256"])


if __name__ == "__main__":
    unittest.main()
