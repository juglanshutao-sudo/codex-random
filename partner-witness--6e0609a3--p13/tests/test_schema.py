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

    def test_show_exhaustion_and_positive_witness(self):
        from explanation import explain
        for source, a, b, phrases in [
            ("contested", "D", "w", ["左侧 C", "次提议被拒", "会形成阻挡对", "已经为 D 保留"]),
            ("holes", "C", "x", ["存在稳定完整分配", "C → x（左第 3"])]:
            profile = Profile(json.loads(Path(f"examples/{source}.json").read_text()))
            result = "\n".join(explain(profile, certificate(profile, a, b)))
            for phrase in phrases:
                self.assertIn(phrase, result)
