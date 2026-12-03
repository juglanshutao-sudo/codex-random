import copy
import subprocess
import sys
import unittest
from math import comb, gcd
from protocol import read
from unity import factor, order_bound
from verify import admissible_orders, audit, validate


class UnityTests(unittest.TestCase):
    def checked(self, coefficients, bounds):
        spec = {"coefficients": coefficients, "orders": bounds}
        cert = factor(spec)
        validate(spec, cert)
        return [(e["order"], e["multiplicity"]) for e in cert["factors"]], cert["cofactor"]

    def test_mixed_orders_endpoint_and_retained_content(self):
        spec = read("examples/mixed.json")
        cert = factor(spec)
        self.assertEqual(cert, read("examples/mixed.certificate.json"))
        self.assertEqual(validate(spec, cert), (6, 8))
        self.assertEqual(self.checked(spec["coefficients"], [2,6])[0], [(2,3),(6,2)])

    def test_totients_and_both_search_bounds(self):
        for degree in range(1,18):
            limit = 2 * degree**2
            admissible = {n: sum(gcd(j,n)==1 for j in range(1,n+1)) for n in range(1,limit+1)}
            expected = {n: k for n,k in admissible.items() if k <= degree}
            actual = {n:k for n,k,_ in admissible_orders(degree,1,10**20)}
            self.assertEqual(actual, expected)
            self.assertLessEqual(max(expected), order_bound(degree))

    def test_integer_and_input_normalization(self):
        self.assertEqual(self.checked([2,-1,0,0], [1,20]), ([], ["2","-1"]))
        self.assertEqual(self.checked([0,-17,0], [1,10**25]), ([], ["0","-17"]))
        self.assertEqual(self.checked([-8], [1,10**25]), ([], ["-8"]))
        huge = 10**5000 + 9
        self.assertEqual(self.checked([-huge, 0, huge], [1,1]), ([(1,1)], [str(huge),str(huge)]))
        self.assertEqual(self.checked([-huge-1, huge], [1,10**25])[0], [])

    def test_shift_large_and_tamper(self):
        for k in (0, 64, 384, 10_000):
            self.assertEqual(self.checked([0]*k + [-7], [1, 10**30]),
                             ([], ["0"]*k + ["-7"]))
            # -7 x^k Phi_2 Phi_3; keep order 2 in the cofactor.
            spec = {"coefficients": [0]*k+[-7,-14,-14,-7], "orders": [3,10**30]}
            cert = factor(spec)
            self.assertEqual(cert["cofactor"], ["0"]*k + ["-7","-7"])
            self.assertEqual(validate(spec, cert), (2,2))
            if k:
                cert["cofactor"].pop(0)
                with self.assertRaisesRegex(ValueError,"zero-root multiplicity mismatch"):
                    validate(spec,cert)

    def test_effective_degree_explanation(self):
        values = [0]*384+[1,0,1]
        for bounds,counts in (([3,6], (3,6,0)), ([10**5,10**20], (0,0,0)),
                              ([3,3], (1,3,1))):
            spec = {"coefficients":values,"orders":bounds}
            report = audit(spec, factor(spec))
            self.assertEqual((report.zero_roots,report.effective_degree), (384,2))
            self.assertEqual((report.candidates,report.largest,report.remainder_checks),counts)

    def test_sparse_radical_lift_and_magnitude_boundary(self):
        for n in (9, 16, 45, 360, 576, 2304):
            values = [-1] + [0]*(n-1) + [1]
            spec = {"coefficients":values, "orders":[n,n]}
            checked = audit(spec, factor(spec))
            self.assertEqual(checked.distinct, sum(gcd(k,n)==1 for k in range(1,n+1)))
        # Strict inequality is required. Equality can have roots on |z|=1.
        self.assertEqual(self.checked([1,2,1],[1,8])[0], [(2,2)])
        spec = {"coefficients": [3,0,-9,2], "orders": [1,100]}
        checked = audit(spec,factor(spec))
        self.assertEqual(checked.magnitude_witness, (2,9,5))
        self.assertEqual(checked.remainder_checks, 0)
        self.assertGreater(checked.candidates, 0)

    def test_multiplicity_80(self):
        self.assertEqual(self.checked([comb(80,i) for i in range(81)], [1,10**24]),
                         ([(2,80)], ["1"]))

    def test_power_minus_one_clipped(self):
        for n in (1,2,6,12,60,105):
            poly = [-1]+[0]*(n-1)+[1]
            bounds = [1, n] if n < 6 else [4,n]
            expected = [(d,1) for d in range(bounds[0], n+1) if n%d == 0]
            self.assertEqual(self.checked(poly, bounds)[0], expected)

    def test_interval_outside_and_single_high_order(self):
        self.assertEqual(self.checked([1,0,1],[5,10**90]), ([], ["1","0","1"]))
        # x^192 - x^96 + 1 = Phi_576, order 3x its degree.
        data = [0]*193
        data[0], data[96], data[-1] = 1,-1,1
        self.assertEqual(self.checked(data,[576,576]), ([(576,1)], ["1"]))

    def test_documented_phi_and_perturbation(self):
        self.assertEqual(self.checked([1,0,-1,0,1],[1,13]), ([(12,1)], ["1"]))
        self.assertEqual(self.checked([-1,0,-1,0,1],[1,13])[0], [])
        sage30 = [1,1,0,-1,-1,-1,0,1,1]
        self.assertEqual(self.checked(sage30,[30,30]), ([(30,1)], ["1"]))

    def test_reject_zero_bad_inputs(self):
        for val in ([],[0,0],[True],[1.0],[" 1"],["1e20"],{}):
            with self.subTest(val=val), self.assertRaises(ValueError):
                self.checked(val,[1,4])
        for bounds in ([0,3],[5,4],[True,4],[1.0,2],[2]):
            with self.subTest(bounds=bounds), self.assertRaises(ValueError):
                self.checked([1,1],bounds)

    def test_false_product_and_tampered_certificate(self):
        spec = read("examples/omission.json")
        with self.assertRaisesRegex(ValueError,"still contains Phi_2"):
            validate(spec, read("examples/forged.json"))
        for prop, value in (("order",2),("multiplicity",True),("multiplicity",10**90),
                            ("coefficients",["1","1"]),("coefficients",["-1","1","0"])):
            cert = factor(spec)
            cert["factors"][0][prop] = value
            with self.subTest(prop=prop), self.assertRaises(ValueError):
                validate(spec,cert)
        base = factor(spec)
        for prop,value in (("orders",[True,2]),("orders",[2,3]),("cofactor",["-1"]),("format","v9")):
            cert = copy.deepcopy(base)
            cert[prop] = value
            with self.subTest(prop=prop), self.assertRaises(ValueError):
                validate(spec,cert)
        with self.assertRaisesRegex(ValueError,"product disagrees"):
            validate({"coefficients":[2,0,-2],"orders":[1,2]},base)

    def test_cli_pipe_and_error_exits(self):
        cmd = [sys.executable,"-B"]
        produced = subprocess.run(cmd+["unity.py","examples/mixed.json"],check=True,capture_output=True)
        parsed = subprocess.run(cmd+["verify.py","--explain","examples/mixed.json","-"],input=produced.stdout,
                                check=True,capture_output=True)
        self.assertIn(b"6 distinct",parsed.stdout)
        self.assertIn(b"x^4 - x^2 + 1",parsed.stdout)
        for data in ('{"coefficients":[0],"orders":[1,2]}', '{"orders":1,"orders":2}'):
            failed = subprocess.run(cmd+["unity.py","-"],input=data,text=True,capture_output=True)
            self.assertEqual(failed.returncode,2)
            self.assertEqual(failed.stdout,"")
        failed = subprocess.run(cmd+["verify.py","examples/omission.json","examples/forged.json"],
                                capture_output=True)
        self.assertEqual(failed.returncode,2)
        self.assertIn(b"still contains Phi_2",failed.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
