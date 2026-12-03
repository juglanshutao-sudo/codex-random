import hashlib

import unittest

from test_triptych import ORIGINAL, PACKAGE, UploadFixture


class ReviewRegressions(UploadFixture, unittest.TestCase):

    def test_single_character_name_rejected(self):
        self.package.rename(self.root / "a")
        self.assertFalse(self.check(ORIGINAL.replace(PACKAGE, "a"))["ok"])

    def test_uppercase_hex_native_grammar(self):
        digest = hashlib.sha256(self.package.read_bytes()).hexdigest()
        report = self.check(ORIGINAL.replace(digest, digest.upper()))
        self.assertFalse(report["ok"])
        self.assertEqual(report["artifacts"][0]["actual"]["digests"]["sha256"], digest)

    def test_damaged_rows_remain_attributable(self):
        (self.root / "ticket.txt").write_bytes(b"1234")
        blob = hashlib.sha256(b"corrupted").hexdigest()
        extra = f" bad 3 ticket.txt\n {blob} four ticket.txt\n bad x absent.deb\n"
        report = self.check(ORIGINAL.replace("Checksums-Sha256:\n", "Checksums-Sha256:\n" + extra))
        by_name = {a["name"]: a for a in report["artifacts"]}
        self.assertEqual(set(by_name), {PACKAGE, "ticket.txt", "absent.deb"})
        self.assertEqual(by_name[PACKAGE]["issues"], [])
        item = by_name["ticket.txt"]
        self.assertEqual(item["actual"]["size"], 4)
        self.assertEqual(len(item["declarations"]), 2)
        self.assertEqual(item["declarations"][0]["raw"], "bad 3 ticket.txt")
        self.assertEqual(item["declarations"][1]["raw"], f"{blob} four ticket.txt")
        self.assertIn("missing entry in Files", item["issues"])
        self.assertIn("missing entry in Checksums-Sha1", item["issues"])
        self.assertNotIn("missing entry in Checksums-Sha256", item["issues"])
        self.assertTrue(any("duplicate entries" in i for i in item["issues"]))
        self.assertTrue(any("size mismatch" in i for i in item["issues"]))
        self.assertTrue(any("digest mismatch" in i for i in item["issues"]))
        self.assertNotIn("conflicting declared sizes", item["issues"])
        self.assertIn("artifact missing or disappeared", by_name["absent.deb"]["issues"])

    def test_ambiguous_column_count_quotes_row(self):
        report = self.check(ORIGINAL + " bad 4 ticket.txt\n")
        self.assertTrue(any("bad 4 ticket.txt" in issue for issue in report["issues"]))
        self.assertEqual([a["name"] for a in report["artifacts"]], [PACKAGE])
