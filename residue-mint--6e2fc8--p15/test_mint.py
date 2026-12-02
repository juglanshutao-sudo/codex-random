"""Independent small-domain DP, published examples, and proof mutation checks."""
import copy
from itertools import combinations
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from gaps import GapIndex
from certificate import checked, save
from mint import build, query, summary


def dp(coins, end):
    reachable = [True]
    for n in range(1, end+1):
        reachable.append(any(c <= n and reachable[n-c] for c in coins))
    return reachable


class MintTests(unittest.TestCase):
    def test_exhaustive_oracle(self):
        cases = queries = 0
        for k in range(1, 5):
            for coins in combinations(range(1, 13), k):
                cert = checked(build(coins))
                scale = math.gcd(*coins)
                norm = [c // scale for c in coins]
                reachable = dp(norm, 180)
                # A run of m consecutive hits proves all later normalized integers are hits.
                self.assertTrue(all(reachable[-min(norm):]))
                gaps = [n for n, ok in enumerate(reachable) if not ok]
                s = summary(cert)
                self.assertEqual(s["normalized"], {
                    "frobenius": max(gaps, default=-1),
                    "conductor": max(gaps, default=-1)+1, "genus": len(gaps)})
                self.assertEqual(s["ambient"]["cofinite"], scale == 1)
                self.assertEqual(s["ambient"]["genus"], len(gaps) if scale == 1 else None)
                self.assertEqual(cert["minima"],
                                 [next(n for n in range(r, 181, min(norm)) if reachable[n])
                                  for r in range(min(norm))])
                for n, member in enumerate(dp(coins, 180)):
                    a = query(cert, n)
                    self.assertEqual(a["member"], member)
                    if member:
                        self.assertTrue(all(c in coins and q >= 1 for c, q in a["terms"]))
                        self.assertEqual(sum(c*q for c, q in a["terms"]), n)
                    queries += 1
                cases += 1
        print(f"Oracle: {cases} generator sets; {queries} membership decisions, including witnesses.")

    def test_reference_examples(self):
        self.assertEqual(build([5,7,11])["minima"], [0,11,7,18,14])
        self.assertEqual(build([3,5])["minima"][1:], [10,5])
        self.assertEqual(build([20,6,9,6]), build([6,9,20]))
        for a,b in combinations(range(2, 35), 2):
            if math.gcd(a,b) == 1:
                s = summary(build([a,b]))["normalized"]
                self.assertEqual((s["frobenius"], s["genus"]), (a*b-a-b, (a-1)*(b-1)//2))

    def test_edges(self):
        self.assertEqual(summary(checked(build([1])))["normalized"],
                         {"frobenius":-1, "conductor":0, "genus":0})
        c = checked(build([12,18,40]))
        self.assertEqual(query(c,-2)["reason"], "negative")
        self.assertEqual(query(c,87)["reason"], "off-lattice")
        self.assertEqual(query(c,86)["reason"], "below-residue-minimum")
        self.assertEqual(query(c,88)["terms"], [(12,4), (40,1)])
        n = 10**700 + 8
        self.assertEqual(sum(c*k for c,k in query(c,n)["terms"]), n)
        for coins in ([], [0], [-1,3], [False], [1000001,1000002]):
            with self.assertRaises(ValueError):
                build(coins)

    def test_mutations(self):
        original = build([3,4,5])
        for key, val in (("minima",[0,4,8]), ("parent_coin",[None,5,5]),
                         ("minima",[0,False,5]), ("coins",[3,4,4]),
                         ("gcd",True), ("modulus",3.0), ("format","bad"), ("extra",0)):
            c = copy.deepcopy(original)
            c[key] = val
            with self.assertRaises(ValueError):
                checked(c)
        # Every vertex now has a real tight predecessor, but 5 is cheaper than 4+4.
        fake = dict(original, minima=[0,4,8], parent_coin=[None,4,4])
        with self.assertRaisesRegex(ValueError, "triangle"):
            checked(fake)

    def test_gap_order_against_enumeration(self):
        counts = selects = 0
        for k in (1, 2, 3):
            for coins in combinations(range(1, 11), k):
                cert = checked(build(coins))
                d = math.gcd(*coins)
                for domain in ("ambient", "normalized"):
                    index = GapIndex(cert, domain)
                    chosen = coins if domain == "ambient" else [c//d for c in coins]
                    holes = [v for v, reached in enumerate(dp(chosen, 100)) if not reached]
                    for a,b in [(-20,-3), (-3,10), (0,100), (14,50), (100,100)]:
                        got = index.interval(a,b)
                        items = [v for v in holes if a <= v <= b]
                        self.assertEqual(got["count"], len(items))
                        self.assertEqual(got["off_lattice"], sum(v % index.scale != 0 for v in items))
                        self.assertEqual(got["on_lattice"]+got["off_lattice"], len(items))
                        self.assertEqual(got["rank_before"], sum(v < a for v in holes))
                        self.assertEqual(got["rank_through"], sum(v <= b for v in holes))
                        counts += 1
                    for rank, v in enumerate(holes, 1):
                        proof = index.select(rank)
                        self.assertEqual((proof["value"], proof["rank_before"], proof["rank_through"]),
                                         (v, rank-1, rank))
                        selects += 1
                    if index.scale == 1:
                        with self.assertRaises(ValueError):
                            index.select(len(holes)+1)
        print(f"Gap order: {counts} bounded counts and {selects} inverse ranks versus direct enumeration.")

    def test_large_gap_order_and_boundaries(self):
        index = GapIndex(checked(build([12,18,40])), "ambient")
        end = 10**700
        self.assertEqual(index.interval(0,end)["count"], end//2 + 22)
        self.assertEqual(index.select(end)["value"], 2*(end-22)-1)
        for a,b in [(9,3), (1,-1)]:
            with self.assertRaises(ValueError):
                index.interval(a,b)
        with self.assertRaises(ValueError):
            index.select(0)
        # Finite domain, huge Frobenius, no scan up to endpoints.
        b = 10**100 + 1
        finite = GapIndex(checked(build([2,b])), "ambient")
        self.assertEqual(finite.select((b-1)//2)["value"], b-2)

    def test_failed_write_preserves_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/"receipt.json"
            first, second = build([3,5]), build([6,9,20])
            save(first, path)
            original = path.read_bytes()

            def interrupted(data, output, **options):
                output.write('{"format":')
                raise OSError("simulated full volume")

            with patch("certificate.json.dump", side_effect=interrupted):
                with self.assertRaisesRegex(OSError, "volume"):
                    save(second, path)
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(list(Path(folder).iterdir()), [path])
            save(second, path)
            self.assertEqual(checked(json.loads(path.read_bytes())), second)

    def test_json_table(self):
        cmd = [sys.executable, "-B", str(Path(__file__).with_name("mint.py"))]
        report = json.loads(subprocess.check_output(cmd+["build","12","18","40","--json","--table"]))
        rows = report["normalized_residues"]
        self.assertEqual(rows[1], {"residue":1, "minimum":49, "parent_coin":20, "predecessor":5,
                                   "gaps":{"first":1,"last":43,"step":6,"count":8}})
        self.assertEqual(sum(row["gaps"]["count"] for row in rows), 22)

    def test_command_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "cert.json"
            cmd = [sys.executable, "-B", str(Path(__file__).with_name("mint.py"))]
            subprocess.run(cmd+["build","20","6","9","--save",str(p)], check=True, capture_output=True)
            subprocess.run(cmd+["verify",str(p)], check=True, capture_output=True)
            a = json.loads(subprocess.check_output(cmd+["query",str(p),"43","44","--json"]))
            self.assertEqual([v["member"] for v in a], [False,True])
            p.write_text("{", encoding="utf-8")
            result = subprocess.run(cmd+["verify",str(p)], capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn(b"Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
