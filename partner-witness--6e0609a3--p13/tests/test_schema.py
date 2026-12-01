import json
from pathlib import Path
import unittest

from audit import verify
from matching import Invalid, Profile, certificate


class CertificateFields(unittest.TestCase):
    def test_incompatible_decision_payloads(self):
        profile = Profile(json.loads(Path("examples/holes.json").read_text()))
        for partner, extra in [("y", {"matching": {"A":"w","B":"x","C":"y","D":"z"}}),
                               ("x", {"unmatched_left":["C"]})]:
            doc = certificate(profile, "C", partner)
            self.assertEqual(verify(profile, doc), 1)
            doc["decision"].update(extra)
            with self.assertRaisesRegex(Invalid, "fields"):
                verify(profile, doc)
