from itertools import permutations, product
import json
from pathlib import Path
import subprocess
import sys
import unittest
from certificate import Invalid, is_lyndon, record, verify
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
