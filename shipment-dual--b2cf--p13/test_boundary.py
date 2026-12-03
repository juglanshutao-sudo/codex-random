"""CLI regression for decimal digit limits and all-or-nothing serialization."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class WireLimits(unittest.TestCase):
    def run_cli(self, script, *args, data=None, limit=None):
        command = [sys.executable, "-B"]
        if limit is not None:
            command += ["-X", f"int_max_str_digits={limit}"]
        command += [str(Path(__file__).with_name(script)), *map(str, args)]
        env = os.environ.copy()
        env.pop("PYTHONINTMAXSTRDIGITS", None)
        return subprocess.run(command, input=data, capture_output=True, env=env)

    def test_fixed_self_loop_4401_digits(self):
        quantity = 10**2200
        network = {"supplies": {"A": 0}, "arcs": [
            {"id": "loop", "from": "A", "to": "A", "lower": quantity,
             "upper": quantity, "cost": quantity}]}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "network.json"
            path.write_text(json.dumps(network))
            proof = self.run_cli("ship.py", path)
            self.assertEqual(proof.returncode, 0, proof.stderr)
            cost = "1" + "0" * 4400
            self.assertEqual(json.loads(proof.stdout, parse_int=str)["cost"], cost)
            receipt = self.run_cli("verify.py", path, "-", "--details", data=proof.stdout)
            self.assertEqual(receipt.returncode, 0, receipt.stderr)
            details = json.loads(receipt.stdout, parse_int=str)
            self.assertEqual(details["cost"], cost)
            self.assertEqual(details["dual_bound"], cost)
            self.assertEqual(details["gap"], "0")
            refused = self.run_cli("ship.py", path, limit=4300)
            self.assertEqual((refused.returncode, refused.stdout), (2, b""))
            self.assertIn(b"cannot encode certificate", refused.stderr)
            self.assertNotIn(b"Traceback", refused.stderr)

    def test_cancelling_line_costs_are_checked_before_writing_audit(self):
        quantity = 10**2200
        network = {"supplies": {"A": 0}, "arcs": [
            {"id": str(sign), "from": "A", "to": "A", "lower": quantity,
             "upper": quantity, "cost": sign * quantity} for sign in (-1, 1)]}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "network.json"
            path.write_text(json.dumps(network))
            proof = self.run_cli("ship.py", path, limit=4300)
            self.assertEqual(proof.returncode, 0, proof.stderr)
            summary = self.run_cli("verify.py", path, "-", data=proof.stdout, limit=4300)
            self.assertEqual(summary.returncode, 0, summary.stderr)
            refused = self.run_cli("verify.py", path, "-", "--details", data=proof.stdout, limit=4300)
            self.assertEqual((refused.returncode, refused.stdout), (2, b""))
            self.assertIn(b"cannot encode audit", refused.stderr)
            self.assertNotIn(b"Traceback", refused.stderr)
            complete = self.run_cli("verify.py", path, "-", "--details", data=proof.stdout)
            self.assertEqual(complete.returncode, 0, complete.stderr)
            self.assertEqual(json.loads(complete.stdout, parse_int=str)["cost"], "0")
