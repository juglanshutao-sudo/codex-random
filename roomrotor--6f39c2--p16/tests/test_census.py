import copy
import json
import unittest

from census import census, check_census
from oracle import all_four, random_profile, stable_matchings
from problem import InputError
from tests.test_roomrotor import cli, sample


class CensusTests(unittest.TestCase):
    def test_all_four(self):
        for prefs in all_four():
            cert = census(prefs)
            checked = check_census(prefs, cert)
            self.assertEqual(checked["stable_count"], len(list(stable_matchings(prefs))))
            self.assertEqual(checked["matchings_checked"], 3)

    def test_large_and_limit(self):
        prefs = random_profile(10, 42)
        cert = census(prefs)
        self.assertEqual(check_census(prefs, cert)["matchings_checked"], 945)
        self.assertEqual(cert["stable_count"], len(list(stable_matchings(prefs))))
        for operation in [lambda: census(random_profile(12, 1)), lambda: check_census(random_profile(12, 1), cert)]:
            with self.assertRaisesRegex(InputError, "945"):
                operation()

    def test_tampered_coverage_and_false_witness(self):
        prefs = sample("no-solution")
        cert = census(prefs)
        self.assertEqual(check_census(prefs, cert)["stable_count"], 0)
        for kind in ("missing", "duplicate-permuted", "false-stable", "partners", "unknown", "total", "count"):
            bad = copy.deepcopy(cert)
            row = bad["cases"][0]
            if kind == "missing":
                bad["cases"].pop()
            elif kind == "duplicate-permuted":
                row["pairs"] = [pair[::-1] for pair in reversed(bad["cases"][1]["pairs"])]
            elif kind == "false-stable":
                row["blocker"] = None
            elif kind == "partners":
                row["blocker"] = row["pairs"][0]
            elif kind == "unknown":
                row["blocker"] = ["?", "0"]
            elif kind == "total":
                bad["total"] = True
            else:
                bad["stable_count"] = False
            with self.subTest(kind=kind), self.assertRaises(InputError):
                check_census(prefs, bad)

    def test_cli_proof_roundtrip(self):
        profile = "examples/no-solution.json"
        gen = cli("census", profile)
        self.assertEqual(gen.returncode, 0, gen.stderr)
        verified = cli("verify-census", profile, "-", stdin=gen.stdout)
        self.assertEqual(json.loads(verified.stdout), {"verified": True, "status": "impossible",
                                                       "matchings_checked": 105, "stable_count": 0})
