from itertools import permutations, product
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from certificate import Alphabet, Invalid, is_lyndon, record, verify
from check_core import factor_partitions
from necklace import issue
from words import factor_runs, least_shift, root_length

ROOT = Path(__file__).resolve().parent


def cli(*args, data=b""):
    return subprocess.run([sys.executable, "-B", str(ROOT / "necklace.py"), *map(str, args)],
                          input=data, capture_output=True, check=False)


def analyze(raw):
    source = {"id": "test", "word": raw}
    return issue(source, record(source))


class Algebra(unittest.TestCase):
    def test_every_certificate_and_suffix_criterion(self):
        for length in range(8):
            for raw in product("abc", repeat=length):
                word = list(raw)
                self.assertEqual(is_lyndon(word),
                                 bool(word) and all(word < word[i:] for i in range(1, length)))
                verify(analyze(word))

    def test_reference_cases(self):
        for word, expected in (("alfa", 3), ("aaba", 3), ("0010", 3), ("aaaaba", 5)):
            self.assertEqual(least_shift(word), expected)
        word = "010010010001000"
        parts, start = [], 0
        for width, count in factor_runs(word):
            parts.extend([word[start:start + width]] * count)
            start += width * count
        self.assertEqual(parts, ["01", "001", "001", "0001", "0", "0", "0"])
        reps = {tuple(analyze(list(p))["representative"]) for p in set(permutations("1123"))}
        self.assertEqual(sorted("".join(r) for r in reps), ["1123", "1132", "1213"])

    def test_false_period_ties_and_form(self):
        cert = analyze("baba")
        for key, value in (("left_shift", 3), ("left_shift", True), ("period", 4), ("orbit_size", 1),
                           ("exponent", 3), ("representative", list("baba")), ("primitive_root", ["b"]),
                           ("factor_runs", [[4, 1]]), ("factor_runs", [[1, 999999999999999]]),
                           ("schema", "old")):
            with self.subTest(key=key, value=value):
                with self.assertRaises(Invalid):
                    verify({**cert, key: value})
        for word, runs in (("bb", [[1, 1], [1, 1]]), ("ab", [[1, 1]]),
                           ("ab", [[1, 1], [1, 1]]), ("ab", [[1, 2]])):
            with self.assertRaises(Invalid):
                verify({**analyze(word), "factor_runs": runs})
        lying = {**analyze("baba"), "left_shift": 0, "representative": list("baba")}
        with self.assertRaisesRegex(Invalid, "strict Lyndon"):
            verify(lying)
        self.assertEqual(root_length("ababa"), 5)

    def test_custom_order_against_offline_definitions(self):
        tokens = ("雨", "x y", "🌀")
        for order in permutations(tokens):
            alphabet = Alphabet(list(order))
            for size in range(5):
                for raw in product(tokens, repeat=size):
                    src = {"id": "multi", "word": list(raw)}
                    cert = issue(src, record(src), alphabet)
                    verify(cert, alphabet)
                    ranked = tuple(order.index(s) for s in raw)
                    candidates = [ranked[i:] + ranked[:i] for i in range(size)] or [()]
                    self.assertEqual(cert["left_shift"], candidates.index(min(candidates)))
                    pieces, pos = [], 0
                    for width, count in cert["factor_runs"]:
                        pieces.extend([ranked[pos:pos + width]] * count)
                        pos += width * count
                    self.assertEqual(list(factor_partitions(ranked)), [pieces])
        for values in (["a", "a"], "abc", None, ["a", 7], [""]):
            with self.assertRaises(Invalid):
                Alphabet(values)

    def test_large_almost_periodic_and_long_run(self):
        for word, expected in (("a" * 100000 + "ba", 100001),
                               ("xy" * 50000, 0), ("雨" * 120000, 0)):
            cert = analyze(word)
            self.assertEqual(cert["left_shift"], expected)
            verify(cert)
        self.assertEqual(factor_runs("雨" * 100000), [[1, 100000]])


class FileWorkflow(unittest.TestCase):
    def test_files_pipes_and_bound_verification(self):
        sample = ROOT / "examples/observations.jsonl"
        expected = (ROOT / "examples/certificates.jsonl").read_bytes()
        made = cli("analyze", data=sample.read_bytes())
        self.assertEqual((made.returncode, made.stdout), (0, expected), made.stderr)
        checked = cli("verify", "--source", sample, data=made.stdout)
        self.assertEqual(checked.returncode, 0, checked.stderr)
        self.assertEqual(json.loads(checked.stdout), {"verified": 8, "source_checked": True})
        for data in (b"", expected + expected, b"\n".join(expected.splitlines()[::-1])):
            self.assertNotEqual(cli("verify", "--source", sample, data=data).returncode, 0)
        cert = json.loads(expected.splitlines()[0])
        cert["source"]["id"] = "other"
        standalone = cli("verify", data=json.dumps(cert).encode())
        self.assertEqual(standalone.returncode, 0)
        bound = cli("verify", "--source", sample, data=json.dumps(cert).encode())
        self.assertNotEqual(bound.returncode, 0)
        self.assertIn(b":1:", bound.stderr)
        self.assertEqual(json.loads(cli("verify", data=b"").stdout)["verified"], 0)

    def test_group_boundary_and_direction(self):
        sample = ROOT / "examples/observations.jsonl"
        result = cli("group", sample)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, (ROOT / "examples/classes.jsonl").read_bytes())
        groups = list(map(json.loads, result.stdout.splitlines()))
        self.assertEqual([len(g["members"]) for g in groups], [2, 2, 1, 1, 1, 1])
        records = ({"id": "a", "word": w} for w in (["ab", "c"], ["a", "bc"],
                                                     ["c", "ab"], "é", "e\u0301"))
        got = cli("group", data="\n".join(map(json.dumps, records)).encode())
        groups = list(map(json.loads, got.stdout.splitlines()))
        self.assertEqual([[m["line"] for m in g["members"]] for g in groups], [[1, 3], [2], [4], [5]])

    @unittest.skipUnless(os.name == "posix", "requires a POSIX pipe")
    def test_write_failure_exit_status(self):
        cmd = [sys.executable, "-B", str(ROOT / "necklace.py"), "analyze",
               str(ROOT / "examples/observations.jsonl")]
        reader, writer = os.pipe()
        os.close(reader)
        with os.fdopen(writer, "wb", buffering=0) as stream:
            broken = subprocess.run(cmd, stdout=stream, stderr=subprocess.PIPE)
        self.assertEqual((broken.returncode, broken.stderr), (1, b""))
        if Path("/dev/full").exists():
            with open("/dev/full", "wb", buffering=0) as stream:
                full = subprocess.run(cmd, stdout=stream, stderr=subprocess.PIPE)
            self.assertEqual(full.returncode, 1)
            self.assertNotIn(b"Exception ignored", full.stderr)

    def test_explicit_order_end_to_end_and_tampering(self):
        base = ROOT / "examples"
        order = base / "reverse-binary.json"
        source = base / "ordered-words.jsonl"
        made = cli("analyze", source, "--alphabet", order)
        self.assertEqual(made.stdout, (base / "ordered-certificates.jsonl").read_bytes())
        self.assertEqual(made.returncode, 0, made.stderr)
        docs = list(map(json.loads, made.stdout.splitlines()))
        self.assertEqual(docs[0]["factor_runs"], [[1, 1], [14, 1]])
        for extra in ([], ["--alphabet", order]):
            checked = cli("verify", "--source", source, *extra, data=made.stdout)
            self.assertEqual(checked.returncode, 0, checked.stderr)
        classes = cli("group", source, "--alphabet", order)
        self.assertEqual([m["left_shift"] for m in json.loads(classes.stdout)["members"]], [1, 0])
        docs[0]["alphabet"].reverse()
        for extra in ([], ["--alphabet", order]):
            bad = cli("verify", *extra, data=json.dumps(docs[0]).encode())
            self.assertEqual(bad.returncode, 1)
        unknown = cli("group", "--alphabet", order, data=b'{"id":"x","word":"q"}')
        self.assertIn(b"-:1: symbol outside alphabet", unknown.stderr)
        empty_order = Alphabet([])
        verify(issue({"id": "e", "word": ""}, [], empty_order), empty_order)
        with self.assertRaises(Invalid):
            verify(analyze(""), empty_order)
        # An equally valid but different order on unused symbols needs an external binding.
        cert = issue({"id": "x", "word": "a"}, ["a"], Alphabet(["a", "b"]))
        verify(cert, Alphabet(["a", "b"]))
        with self.assertRaisesRegex(Invalid, "expected order"):
            verify(cert, Alphabet(["b", "a"]))

    def test_bad_rows_and_locations(self):
        good = b'{"id":"ok","word":[]}\n'
        for bad in (b"\n", b"invalid", b"\xff", b"[]", b'{"id":"x","word":[1]}',
                    b'{"id":"x","word":[""]}', b'{"id":"x","word":"a","word":"b"}',
                    b'{"id":"x","word":"\\ud800"}'):
            got = cli("analyze", data=good + bad)
            self.assertEqual(got.returncode, 1)
            self.assertIn(b"-:2:", got.stderr)
            self.assertEqual(len(got.stdout.splitlines()), 1)
        self.assertNotEqual(cli("verify", "-", "--source", "-").returncode, 0)


if __name__ == "__main__":
    unittest.main()
