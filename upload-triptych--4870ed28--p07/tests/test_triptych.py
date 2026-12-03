import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
import triptych

CLEAN = BASE / "examples" / "clean"
PACKAGE = next(CLEAN.glob("*.deb")).name
ORIGINAL = next(CLEAN.glob("*.changes")).read_text()


class UploadFixture:
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / "test.changes"
        self.path.write_text(ORIGINAL)
        self.package = self.root / PACKAGE
        shutil.copy(CLEAN / PACKAGE, self.package)

    def check(self, text=None):
        if text is not None:
            self.path.write_text(text)
        return triptych.inspect(self.path, self.root)

    def cli(self, path=None):
        return subprocess.run(
            [sys.executable, str(BASE / "triptych.py"), "--json", str(path or self.path)],
            text=True, capture_output=True, timeout=5)


class UploadTests(UploadFixture, unittest.TestCase):
    def test_dpkg_generated_sample(self):
        report = self.check()
        self.assertTrue(report["ok"])
        self.assertEqual(report["artifacts"][0]["actual"]["size"], 836)
        self.assertEqual(report["artifacts"][0]["declarations"][0]["section"], "misc")
        command = self.cli()
        self.assertEqual(command.returncode, 0)
        self.assertEqual(json.loads(command.stdout), report)

    def test_wrong_files_size_correct_sha(self):
        report = self.check((BASE / "examples/conflict.changes").read_text())
        problems = report["artifacts"][0]["issues"]
        self.assertIn("conflicting declared sizes", problems)
        self.assertIn("Files line 22: size mismatch", problems)
        self.assertEqual(self.cli().returncode, 1)

    def test_missing_and_changed_bytes(self):
        blob = self.package.read_bytes()
        self.package.write_bytes(bytes([blob[0] ^ 1]) + blob[1:])
        issues = self.check()["artifacts"][0]["issues"]
        self.assertEqual(len([s for s in issues if "digest mismatch" in s]), 3)
        self.package.unlink()
        self.assertIsNone(self.check()["artifacts"][0]["actual"])

    def test_extra_fields_same_algorithm_conflict(self):
        md5 = "0" * 32
        sha512 = hashlib.sha512(self.package.read_bytes()).hexdigest()
        text = ORIGINAL + f"Checksums-Md5:\n {md5} 836 {PACKAGE}\nChecksums-Sha512:\n {sha512} 836 {PACKAGE}\n"
        report = self.check(text)
        artifact = report["artifacts"][0]
        self.assertIn("conflicting declared md5 digests", artifact["issues"])
        self.assertEqual(artifact["actual"]["digests"]["sha512"], sha512)

    def test_shuffled_file_sets_keep_partial_evidence(self):
        (self.root / "extra.bin").write_bytes(b"")
        value = hashlib.sha256(b"").hexdigest()
        text = ORIGINAL.replace("Checksums-Sha256:\n", f"Checksums-Sha256:\n {value} 0 extra.bin\n")
        artifacts = self.check(text)["artifacts"]
        self.assertEqual(artifacts[0]["name"], "extra.bin")
        self.assertEqual(artifacts[0]["issues"], ["missing entry in Files", "missing entry in Checksums-Sha1"])
        self.assertEqual(artifacts[1]["issues"], [])

    def test_multifile_permuted_rows(self):
        (self.root / "other.txt").write_bytes(b"")
        rows = {}
        for field in triptych.REQUIRED:
            digest = hashlib.new(triptych.FIELDS[field], b"").hexdigest()
            metadata = " byhand -" if field == "Files" else ""
            rows[field] = f" {digest} 0{metadata} other.txt\n"
        text = ORIGINAL + rows["Files"]
        for field in triptych.REQUIRED[1:]:
            text = text.replace(field + ":\n", field + ":\n" + rows[field])
        report = self.check(text.replace("\n", "\r\n"))
        self.assertTrue(report["ok"])
        self.assertEqual(len(report["artifacts"]), 2)

    def test_duplicate_field_and_rows(self):
        last = ORIGINAL.splitlines()[-1]
        report = self.check(ORIGINAL + f"fIlEs:\n{last}\n")
        self.assertTrue(any("duplicate field" in i for i in report["issues"]))
        item = report["artifacts"][0]
        self.assertTrue(any("duplicate entries" in i for i in item["issues"]))
        self.assertEqual(len(item["declarations"]), 4)

    def test_grammar_and_missing_field(self):
        src = ORIGINAL[:ORIGINAL.index("Checksums-Sha1:")]
        for bad in (src, ORIGINAL.replace("836 misc", "-9 misc"), ORIGINAL.replace("836 misc", "9"*5000+" misc"),
                    ORIGINAL.replace("32c64566", "z2c64566"), ORIGINAL.replace("Files:\n ", "Files: "),
                    ORIGINAL + "Checksums-Sha3:\n ab 1 foo\n"):
            with self.subTest(prefix=bad[-70:]):
                self.assertFalse(self.check(bad)["ok"])
        for bad in (ORIGINAL+"\nOther: second stanza\n", " no field", ORIGINAL+"unindented\n", ORIGINAL+"\x0b"):
            with self.subTest(prefix=bad[-70:]), self.assertRaises(triptych.ManifestError):
                self.check(bad)
        self.path.write_bytes(b"\xff")
        self.assertEqual(self.cli().returncode, 2)

    def test_signed_envelope_never_authenticates(self):
        header = triptych.START + "\nHash: SHA256\n\n"
        # Opaque stand-in exercises boundaries only, no signature assertion.
        wrapper = header + ORIGINAL + triptych.SIGNATURE + "\n\nopaque\n" + triptych.END + "\n"
        result = self.check(wrapper)
        self.assertTrue(result["ok"])
        self.assertEqual(result["envelope"], "cleartext-envelope-unverified")
        for broken in (wrapper.split(triptych.END)[0], wrapper + "Other: forged\n"):
            with self.assertRaises(triptych.ManifestError):
                self.check(broken)

    def test_directory_boundaries(self):
        for unsafe in ("../outside", "/absolute.deb", "dir/file", ".", "..", "a\\b"):
            with self.subTest(unsafe=unsafe):
                report = self.check(ORIGINAL.replace(PACKAGE, unsafe))
                self.assertEqual(report["artifacts"], [])
                self.assertFalse(report["ok"])
        self.package.unlink()
        self.package.symlink_to(CLEAN / PACKAGE)
        self.assertIn("symlink refused", self.check(ORIGINAL)["artifacts"][0]["issues"])
        self.package.unlink()
        os.mkfifo(self.package)
        self.assertEqual(self.cli().returncode, 1)
        self.package.unlink()
        self.package.mkdir()
        self.assertIn("not a regular file", self.check()["artifacts"][0]["issues"])

    def test_file_replaced_during_read(self):
        real_read = os.read
        def replace_on_read(fd, amount):
            data = real_read(fd, amount)
            if data:
                new = self.root / "new"
                new.write_bytes(data)
                new.replace(self.package)
            return data
        with mock.patch.object(triptych.os, "read", side_effect=replace_on_read):
            artifact = self.check()["artifacts"][0]
        self.assertIsNone(artifact["actual"])
        self.assertIn("artifact changed while reading", artifact["issues"])

    def test_cli_missing_input_and_fifo(self):
        self.assertEqual(self.cli(self.root / "absent").returncode, 2)
        self.path.unlink()
        os.mkfifo(self.path)
        self.assertEqual(self.cli().returncode, 2)


if __name__ == "__main__":
    unittest.main()
