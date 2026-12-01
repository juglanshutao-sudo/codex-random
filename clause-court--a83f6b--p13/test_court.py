"""Offline tests, including exercises through the public CLI."""
from copy import deepcopy
from itertools import product
from pathlib import Path
import json
import random
import subprocess
import sys
import tempfile
import unittest

from checker import check
from dimacs import parse, read_bytes, MAX_BYTES
from solver import solve
from spike import census

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE / "examples"


def certify(formula):
    return {"format": "clause-court/1", "sha256": formula.digest,
            **solve(formula.variables, formula.clauses)}


def cli(*args):
    return subprocess.run([sys.executable, str(HERE / "court.py"), *map(str, args)],
                          capture_output=True, text=True)


class ClauseCourt(unittest.TestCase):
    def test_v0_exhaustive_census(self):
        self.assertEqual(census(), {"formulas": 512, "SAT": 95, "UNSAT": 417,
                                    "deletion_witnesses": 636})

    def test_seeded_branching_differential(self):
        rng = random.Random(844)
        for _ in range(240):
            n = rng.randrange(3, 8)
            raw = [[rng.choice((-1, 1)) * rng.randint(1, n)
                    for _ in range(rng.randint(1, 5))]
                   for _ in range(rng.randint(1, 27))]
            text = f"p cnf {n} {len(raw)}\n" + "".join(
                " ".join(map(str, c)) + " 0\n" for c in raw)
            formula = parse(text.encode())
            models = [m for m in product((False, True), repeat=n) if all(
                any((literal > 0) == m[abs(literal) - 1] for literal in c) for c in raw)]
            certificate = certify(formula)
            self.assertEqual(certificate["status"], "SAT" if models else "UNSAT")
            check(formula, certificate)

    def test_zero_inputs(self):
        for data, status, extras in [(b"p cnf 0 0", "SAT", {"model": []}),
                                     (b"p cnf 0 1\n0", "UNSAT", {"core": [1]})]:
            f = parse(data)
            c = certify(f)
            self.assertEqual(c["status"], status)
            self.assertTrue(extras.items() <= c.items())
            check(f, c)

    def test_clause_boundaries_and_duplicates(self):
        f = parse(b"c before\np cnf 2 4\n1 1\nc middle\n0 1 0 -1\n0 2 -2 0")
        self.assertEqual(f.clauses, ((1, 1), (1,), (-1,), (2, -2)))
        c = certify(f)
        self.assertEqual(c["core"], [2, 3])
        check(f, c)

    def test_inclusion_minimal_can_be_longer(self):
        f = parse(read_bytes(EXAMPLES / "two-conflicts.cnf"))
        self.assertEqual(certify(f)["core"], [3, 4, 5])
        self.assertEqual(solve(3, f.clauses[:2])["core"], [1, 2])

    def test_profile_boundaries(self):
        data = "p cnf 14 15\n1 0\n" + "".join(f"-{i} {i+1} 0\n" for i in range(1,14)) + "-14 0"
        f = parse(data.encode())
        self.assertIn("16384 assignments", check(f, certify(f)))
        parse(b"p cnf 1 128\n" + b"0 " * 128)
        parse(b"p cnf 1 1\n" + b"1 " * 2048 + b"0")
        for bad in (b"p cnf 15 0", b"p cnf 0 129", b"p cnf 1 1\n" + b"1 " * 2049 + b"0"):
            with self.assertRaisesRegex(ValueError, "profile limit"):
                parse(bad)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "too-big.cnf"
            path.write_bytes(b" " * (MAX_BYTES + 1))
            with self.assertRaisesRegex(ValueError, "exceeds"):
                read_bytes(path)

    def test_malformed_source(self):
        for raw in (b"", b"p nnf 1 0", b"p cnf 1 1\n1", b"p cnf 1 0\n0",
                    b"p cnf 2 2\n0", b"p cnf 1 -1", b"p cnf 0 0\np cnf 0 0",
                    b"p cnf 1 1\n2 0", b"p cnf 1 1\n-0", b"p cnf 1 1\nx 0"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse(raw)

    def test_invalid_certificates(self):
        f = parse(read_bytes(EXAMPLES / "chain.cnf"))
        good = certify(f)
        for replacement in ({"sha256": "0" * 64}, {"core": []}, {"core": [0]},
                            {"core": [1,1]}, {"core": [True]}, {"witnesses": []},
                            {"status": "SAT", "model": [True] * 4},
                            {"status": "SAT", "model": [1] * 4}):
            with self.subTest(replacement=replacement), self.assertRaises(ValueError):
                check(f, {**good, **replacement})
        cert = deepcopy(good)
        cert["witnesses"][0]["model"] = [True] * 4
        with self.assertRaisesRegex(ValueError, "disagrees"):
            check(f, cert)
        cert = deepcopy(good)
        cert["witnesses"][1]["removed"] = cert["witnesses"][0]["removed"]
        with self.assertRaisesRegex(ValueError, "repeated"):
            check(f, cert)

    def test_rejects_ambiguous_file_certificates(self):
        cases = [
            ("repair", {"core": [1], "witnesses": []}),
            ("chain", {"model": [True] * 4}),
            ("repair", {"checked": True}),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "forged.json"
            for example, addition in cases:
                cert = json.loads((EXAMPLES / f"{example}.json").read_text())
                cert.update(addition)
                path.write_text(json.dumps(cert))
                checked = cli("verify", EXAMPLES / f"{example}.cnf", path)
                with self.subTest(example=example, addition=addition):
                    self.assertEqual(checked.returncode, 2)
                    self.assertIn("unexpected certificate field", checked.stderr)
            cert = json.loads((EXAMPLES / "chain.json").read_text())
            cert["witnesses"][0]["checked"] = True
            path.write_text(json.dumps(cert))
            checked = cli("verify", EXAMPLES / "chain.cnf", path)
            self.assertEqual(checked.returncode, 2)
            self.assertIn("unexpected witness field", checked.stderr)

    def test_forged_mus_with_plausible_witnesses(self):
        result = cli("verify", EXAMPLES / "forgery.cnf", EXAMPLES / "forgery.json")
        self.assertEqual(result.returncode, 2)
        self.assertIn("has a satisfying assignment [True, True]", result.stderr)

    def test_cli_roundtrip_and_file_safety(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "certificate.json"
            for name in ("chain", "repair", "two-conflicts"):
                source = EXAMPLES / f"{name}.cnf"
                solved = cli("solve", source, "-o", out)
                self.assertEqual(solved.returncode, 0, solved.stderr)
                self.assertEqual(out.read_bytes(), (EXAMPLES / f"{name}.json").read_bytes())
                checked = cli("verify", source, out)
                self.assertEqual(checked.returncode, 0, checked.stderr)
                self.assertIn(json.loads(out.read_text())["status"], checked.stdout)
            other = Path(tmp) / "other.cnf"
            other.write_bytes(b"p cnf 0 0")
            self.assertEqual(cli("solve", other, "-o", other).returncode, 2)
            self.assertEqual(other.read_bytes(), b"p cnf 0 0")
            self.assertEqual(cli("verify", other, out).returncode, 2)
            before = out.read_bytes()
            other.write_bytes(b"bad")
            self.assertEqual(cli("solve", other, "-o", out).returncode, 2)
            self.assertEqual(out.read_bytes(), before)
            out.write_text('{"format":"one","format":"two"}')
            self.assertIn("duplicate JSON key", cli("verify", EXAMPLES / "chain.cnf", out).stderr)


if __name__ == "__main__":
    unittest.main()
