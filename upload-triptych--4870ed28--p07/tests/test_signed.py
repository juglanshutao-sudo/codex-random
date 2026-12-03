import json
import shutil
import subprocess
import sys
import unittest

from test_triptych import BASE, ORIGINAL, UploadFixture

SIGNED = BASE / "examples/signed"


@unittest.skipUnless(shutil.which("sqv"), "install sqv for optional keyring tests")
class KeyringChecks(UploadFixture, unittest.TestCase):
    def verified(self, keyring=None):
        return subprocess.run(
            [sys.executable, str(BASE / "triptych.py"), "--json", "--keyring",
             str(keyring or SIGNED / "demo-key.asc"), str(self.path)],
            capture_output=True, text=True, timeout=10)

    def test_signed_fixture_and_physical_line_numbers(self):
        shutil.copy(SIGNED / "paper-folio.changes", self.path)
        result = self.verified()
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["envelope"], "cleartext-signature-verified")
        row = report["artifacts"][0]["declarations"][0]
        self.assertIn(row["digest"], self.path.read_text().splitlines()[row["line"] - 1])

    def test_keyring_refuses_unsigned_and_forged(self):
        self.path.write_text(ORIGINAL)
        self.assertEqual(self.verified().returncode, 2)
        signed = (SIGNED / "paper-folio.changes").read_text()
        self.path.write_text(signed.replace("Urgency: medium", "Urgency: critical"))
        changed = self.verified()
        self.assertEqual(changed.returncode, 2)
        self.assertEqual(changed.stdout, "")
        self.assertIn("verification failed", changed.stderr)

    def test_verified_manifest_still_checks_changed_artifact(self):
        shutil.copy(SIGNED / "paper-folio.changes", self.path)
        self.package.write_bytes(b"damaged")
        result = self.verified()
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stdout)
        self.assertEqual(report["envelope"], "cleartext-signature-verified")
        self.assertTrue(any("digest mismatch" in i for i in report["artifacts"][0]["issues"]))

    def test_missing_keyring_fails_closed(self):
        shutil.copy(SIGNED / "paper-folio.changes", self.path)
        result = self.verified(self.root / "absent-keyring")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
