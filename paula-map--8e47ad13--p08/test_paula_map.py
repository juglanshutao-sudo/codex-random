from pathlib import Path
import unittest
from paula_map import inventory, FormatError

FIXTURE = Path(__file__).parent / "examples/openmpt-loader.mod"


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.raw = bytearray(FIXTURE.read_bytes())

    def test_upstream_fixture(self):
        r = inventory(self.raw)
        self.assertEqual(len(r["samples"]), 31)
        self.assertEqual(r["patterns"][0]["orders"], [0, 3])
        self.assertEqual(r["samples"][0]["loop_range"], [4156, 4284])
        self.assertEqual((r["samples"][0]["stored_refs"], r["samples"][0]["order_refs"]), (20, 21))
        self.assertEqual([v["slot"] for v in r["findings"]], [2, 3, 4])

    def test_inactive_order_tail_and_unsequenced_high_slot(self):
        self.raw[956] = 3
        hidden = bytearray(1024)
        hidden[1020:1024] = bytes.fromhex("1000f000")  # last cell names slot 31
        self.raw[4156:4156] = hidden
        r = inventory(self.raw)
        self.assertEqual(r["samples"][0]["byte_range"], [5180, 6424])
        self.assertEqual(r["patterns"][3]["orders"], [])
        self.assertEqual((r["samples"][30]["stored_refs"], r["samples"][30]["order_refs"]), (1, 0))

    def test_tail_garbage_is_not_a_stored_pattern(self):
        self.raw[1079] = 255
        self.assertEqual(len(inventory(self.raw)["patterns"]), 3)

    def test_invalid_loop_is_reported_without_inventing_a_range(self):
        self.raw[46:48] = b'\x03\x00'
        r = inventory(self.raw)
        self.assertIsNone(r["samples"][0]["loop_range"])
        self.assertIn({"slot": 1, "issue": "loop-outside-sample"}, r["findings"])

    def test_no_loop_sentinel(self):
        self.raw[48:50] = b'\x00\x01'
        self.assertIsNone(inventory(self.raw)["samples"][0]["loop_range"])

    def test_reject_unverifiable_layout(self):
        for raw in (self.raw[:-1], self.raw + b"tag", self.raw[:600]):
            with self.subTest(size=len(raw)), self.assertRaises(FormatError):
                inventory(raw)

    def test_invalid_order_signature_and_slot(self):
        for offset, byte in ((950, 0), (952, 128), (1080, 0), (1084, 32)):
            v = self.raw.copy()
            v[offset] = byte
            with self.subTest(offset=offset), self.assertRaises(FormatError):
                inventory(v)


if __name__ == "__main__":
    unittest.main()
