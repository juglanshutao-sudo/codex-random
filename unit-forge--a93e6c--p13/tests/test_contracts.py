import json
from pathlib import Path
import subprocess
import sys
import unittest

from unit_forge import Diagnostic, run


class Contracts(unittest.TestCase):
    def test_exponent_spelling_and_projected_bound(self):
        for n in (1, 10, 5000):
            self.assertEqual(run("show 1e-" + "0"*n + "1")[0]["exact"], "1/10")
        with self.assertRaises(Diagnostic) as error:
            run("show 1e300^4 -> [(mm/m)^32]")
        self.assertEqual(error.exception.code, "E_LIMIT")
        self.assertEqual(error.exception.token.text, "(mm/m)^32")

    def test_exact_physical_assertions(self):
        source = ("let assert = 2[W]\nassert 1[kW]*1[h] == 3600000[J]\n"
                  "assert degC(0) == degF(32)\nassert assert == 2[W]\nshow assert")
        self.assertEqual(len(run(source)), 1)
        for condition, code in [("1[m] == 1[s]", "E_DIM"),
                                ("K(1) == 1[dK]", "E_AFFINE"),
                                ("degF(33) == degC(0)", "E_ASSERT")]:
            script = Path(__file__).resolve().parents[1] / "unit_forge.py"
            result = subprocess.run([sys.executable, script, "--json"],
                                    input="show 7\nassert " + condition,
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")
            d = json.loads(result.stderr)["error"]
            self.assertEqual((d["code"], d["line"]), (code, 2))
            self.assertEqual(d["end_column"] - d["column"], 2)
