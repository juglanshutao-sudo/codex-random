import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

from check import check
from passport import solve


ROOT = Path(__file__).resolve().parents[1]


class Verification(unittest.TestCase):
    def test_schema_and_tampering(self):
        req = {"generators":[[1,1],[1,-2]],"targets":[[2,-1],[1,0]]}
        cert = solve(req)
        self.assertEqual(check(req, cert)["targets"], 2)
        for path, bad in [
            (("rank",), True), (("index",), 2), (("basis",0,1), False),
            (("basis_coefficients",0), [3,1]), (("results",), []),
            (("results",1,"target"), [2,0]), (("results",0,"coefficients"), [0,0]),
            (("results",1,"basis_coordinates"), [0,1]), (("results",1,"member"), True),
            (("results",1,"remainder"), [4,0]), (("results",1,"coefficients"), [False,0]),
        ]:
            altered = copy.deepcopy(cert)
            field = altered
            for k in path[:-1]:
                field = field[k]
            field[path[-1]] = bad
            with self.subTest(path=path), self.assertRaises(ValueError):
                check(req, altered)

    def test_false_sublattice(self):
        # Witnesses prove only inclusion in one direction. A proper sublattice
        # with valid witnesses still must be rejected, even without any queries.
        req = {"generators":[[1,0],[0,1]], "targets":[]}
        cert = {"rank":2, "index":2, "basis":[[2,0],[0,1]],
                "basis_coefficients":[[2,0],[0,1]], "results":[]}
        with self.assertRaisesRegex(ValueError, "missing from the claimed lattice"):
            check(req, cert)

    def test_equality_and_modular_obstructions(self):
        cases = [
            ([], [[0,1],[1,-2]]),
            ([[0,-6],[0,9]], [[1,3],[0,1]]),
            ([[-6,0],[10,0]], [[2,1],[1,0]]),
            ([[6,9],[-10,-15]], [[1,1],[2,3],[-2,-3]]),
            ([[6,4],[9,0]], [[0,1],[1,4],[-6,-4]]),
            ([[1,0],[0,1]], [[1,4]]),
        ]
        kinds = set()
        for generators, targets in cases:
            req = {"generators":generators, "targets":targets}
            cert = solve(req)
            check(req, cert)
            for record in cert["results"]:
                if not record["member"]:
                    m = record["obstruction"]["modulus"]
                    kinds.add((cert["rank"], bool(m)))
        self.assertEqual(kinds,{(0,False),(1,True),(1,False),(2,True)})

    def test_obstruction_tampering_and_older_format(self):
        req = {"generators":[[3,0],[1,2]], "targets":[[1,0]]}
        baseline = solve(req)
        for field, bad in (("normal",[0,1]),("normal",[1,0]),("modulus",1),
                           ("target_value",0),("target_value",True)):
            cert = copy.deepcopy(baseline)
            cert["results"][0]["obstruction"][field] = bad
            with self.subTest(field=field), self.assertRaises(ValueError):
                check(req,cert)
        del baseline["results"][0]["obstruction"]
        with self.assertRaisesRegex(ValueError, "missing obstruction"):
            check(req, baseline)
        del baseline["format"]
        self.assertTrue(check(req, baseline)["verified"])

    def test_cli(self):
        path = str(ROOT / "samples/sage-module.json")
        cmd = [sys.executable, str(ROOT / "check.py"), path, "-"]
        cert = (ROOT / "evidence/sage-module.json").read_text()
        r = subprocess.run(cmd,input=cert,text=True,capture_output=True)
        self.assertEqual((r.returncode, json.loads(r.stdout)["verified"]),(0, True))
        r = subprocess.run(cmd,input=cert.replace('"rank": 2','"rank": false'),text=True,capture_output=True)
        self.assertEqual((r.returncode, r.stdout), (2,""))
