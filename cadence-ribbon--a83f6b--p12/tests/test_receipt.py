import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_render import cli, SCRIPT


def check(folder, receipt=None):
    cmd = [sys.executable, "-O", str(SCRIPT.with_name("verify.py")), str(folder)]
    if receipt is not None:
        cmd += ["--receipt", str(receipt)]
    return subprocess.run(cmd, capture_output=True, text=True)


class ReceiptTests(unittest.TestCase):
    def test_tamper_and_independent_semantics(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "base"
            self.assertEqual(cli("render", "bobbin", "--out", base).returncode, 0)
            self.assertEqual(check(base).returncode, 0, check(base).stderr)
            trusted = Path(tmp) / "trusted.json"
            shutil.copyfile(base/"receipt.json", trusted)
            for target in ("audio.wav", "beats.csv", "score.json"):
                with self.subTest(target=target):
                    f = base / target
                    old = f.read_bytes()
                    f.write_bytes(old[:-2] + bytes([old[-2]^1]) + old[-1:])
                    self.assertNotEqual(check(base, trusted).returncode, 0)
                    f.write_bytes(old)
            # With an entirely re-issued local receipt the independent phase test
            # must still reject a displaced note. An external receipt binds the bytes.
            ledger = base / "beats.csv"
            original = ledger.read_bytes()
            with ledger.open() as f:
                rows = list(csv.DictReader(f))
            rows[9]["frame"] = str(int(rows[9]["frame"])+6)
            rows[9]["seconds"] = str(round(int(rows[9]["frame"])/44100, 7))
            with ledger.open("w", newline="") as f:
                out = csv.DictWriter(f, fieldnames=rows[0].keys())
                out.writeheader()
                out.writerows(rows)
            receipt = json.loads(trusted.read_text())
            receipt["sha256"]["beats.csv"] = hashlib.sha256(ledger.read_bytes()).hexdigest()
            (base/"receipt.json").write_text(json.dumps(receipt))
            self.assertIn("phase", check(base).stderr)
            self.assertIn("beats.csv", check(base, trusted).stderr)
            ledger.write_bytes(original)
            # A coherent re-issue with a new seed label remains detectable via the retained receipt.
            manifest = base / "score.json"
            m = json.loads(manifest.read_text())
            m["seed"] += 1
            manifest.write_text(json.dumps(m))
            receipt = json.loads(trusted.read_text())
            receipt["sha256"]["score.json"] = hashlib.sha256(manifest.read_bytes()).hexdigest()
            (base/"receipt.json").write_text(json.dumps(receipt))
            self.assertEqual(check(base).returncode, 0)
            self.assertIn("score.json", check(base, trusted).stderr)
