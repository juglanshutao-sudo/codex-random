"""Exercise the CLI at the verifier's large-scalar counterexample."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class WideOutputTests(unittest.TestCase):
    def check_product(self, factor, expected):
        data = {"expression": "," * 31 + "->",
                "operands": [{"shape": [], "values": [factor]} for _ in range(32)]}
        cmd = [sys.executable, "-B", str(Path(__file__).with_name("cli.py"))]
        with tempfile.TemporaryDirectory() as temporary:
            problem = Path(temporary) / "input.json"
            certificate = problem.with_name("out.json")
            problem.write_text(json.dumps(data))
            raw = subprocess.check_output([*cmd, "compare", str(problem), "--json"])
            certificate.write_bytes(raw)
            self.assertEqual(json.loads(raw)["result"]["values"], [expected])
            subprocess.run([*cmd, "verify", str(problem), str(certificate)], check=True,
                           stdout=subprocess.DEVNULL)
            self.assertIn(expected, subprocess.check_output([*cmd, "compare", str(problem)], text=True))

    def test_4481_digit_integer(self):
        self.check_product(10**140, "1" + "0" * 4480)

    def test_4481_digit_denominator(self):
        self.check_product("1/" + "1" + "0"*140, "1/1" + "0"*4480)
