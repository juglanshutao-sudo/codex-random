import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from orbits import CAT, IDENTITY, Setup, observe

ROOT = Path(__file__).resolve().parent


class Dynamics(unittest.TestCase):
    def test_published_landmarks(self):
        for n, period in ((29, 7), (161, 24)):
            with self.subTest(n=n):
                result, _ = observe(Setup(n, CAT, 1, (0, 0, 1, 1)))
                self.assertEqual(result["order"], period)
                self.assertEqual(result["support_return"], 1)

    def test_hand_trace(self):
        # Mod 4, (1,0)->(1,1)->(2,3)->(1,0); coordinates are column vectors.
        result, rows = observe(Setup(4, CAT, 2, (1, 0, 1, 1)))
        self.assertEqual(result["support_return"], 3)
        self.assertEqual(result["spectrum"], {1: 1, 3: 5})
        self.assertEqual([r[1] for r in rows[:3]], [[1,0,0,0],[1,0,0,0],[0,0,0,1]])

    def test_full_support(self):
        result, rows = observe(Setup(8, CAT, 2, (0,0,8,8)))
        self.assertEqual(result["support_return"], 1)
        self.assertTrue(all(row[2:] == (64,2.0) for row in rows))

    def test_modular_not_integer_automorphism(self):
        result, _ = observe(Setup(5, (2,0,0,2), 1, (0,0,1,1)))
        self.assertEqual(result["spectrum"], {1:1, 4:6})

    def test_invalid_setups(self):
        for cfg in [Setup(6,(2,0,0,1),2,(0,0,2,2)), Setup(6,IDENTITY,4,(0,0,1,1)),
                    Setup(6,CAT,2,(5,5,2,2)), Setup(1,CAT,1,(0,0,1,1))]:
            with self.assertRaises(ValueError):
                observe(cfg)

    def test_cli_roundtrip(self):
        with TemporaryDirectory() as temp:
            target = Path(temp) / "case"
            cmd = [sys.executable, str(ROOT/"turnstile.py"), "case", "--n", "8", "--out", str(target)]
            completed = subprocess.run(cmd, capture_output=True, text=True, check=True)
            summary = json.loads(completed.stdout)
            with (target/"trace.csv").open() as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(int(rows[summary["order"]]["intersection"]), summary["mass"])
            self.assertTrue(all(sum(map(int, row["counts_y_then_x"].split())) == summary["mass"] for row in rows))
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)


if __name__ == "__main__":
    unittest.main()
