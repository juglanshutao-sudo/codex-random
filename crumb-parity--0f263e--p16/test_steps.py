"""Regression for the V1 trim-replay finding."""
import json
from pathlib import Path
from subprocess import check_output
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parent


class StepTest(unittest.TestCase):
    def test_step_two_reasons(self):
        scenarios = [
            ([5,5,0], ["M1=5/3", "M2=5/3", "M3=0", "Highest: M1, M2", "No trim"]),
            ([7,3,3], ["M1=7/3", "M2=1", "M3=1", "Highest: M1.", "M2, M3", "1/7"]),
            ([3,0,0], ["M1=1", "M2=0", "M3=0", "M2, M3", "at 0"]),
        ]
        with TemporaryDirectory() as d:
            source, result = (Path(d)/s for s in ("profile.json","cert.json"))
            for density, expected in scenarios:
                profile = {"bounds":[0,"1/3","2/3",1], "density":{"A":[1,1,1],"B":density,"C":[0,3,1]}}
                source.write_text(json.dumps(profile))
                cli = [sys.executable, "-B", str(ROOT/"cake.py")]
                check_output([*cli,"divide",source,"-o",result])
                line = check_output([*cli,"replay",source,result,"--step","2"],text=True)
                for fragment in expected:
                    self.assertIn(fragment,line)


if __name__ == "__main__":
    unittest.main()
