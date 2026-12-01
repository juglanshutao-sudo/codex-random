from pathlib import Path
import subprocess
import sys
import unittest


@unittest.skipUnless(Path("/dev/full").is_char_device(), "requires a full-device simulator")
class OutputFailure(unittest.TestCase):
    def test_full_destination(self):
        for flags in ([], ["--json"]):
            with open("/dev/full", "wb") as sink:
                result = subprocess.run([sys.executable, "-B", "hdu_ledger.py", *flags,
                                         "examples/night.fits"], stdout=sink, stderr=subprocess.PIPE)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn(b"Exception ignored", result.stderr)
