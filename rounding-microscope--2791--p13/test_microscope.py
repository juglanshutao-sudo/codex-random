import unittest
from fractions import Fraction
from microscope import E5M2 as F, convert, calculate, describe, parse_bits


class Boundaries(unittest.TestCase):
    def check(self, text, mode, expected):
        self.assertEqual(convert(F, text, mode)["result"]["raw"], expected)

    def test_even_both_sides(self):
        self.check("1.125", "even", 0x3c)
        self.check("1.375", "even", 0x3e)
        self.check("1.125000000000000000000000000000000001", "even", 0x3d)

    def test_signs(self):
        self.check("-0.0", "up", 0x80)
        self.check("-1/131072", "up", 0x80)
        self.check("-1/131072", "down", 0x81)
        self.check("-1/131072", "even", 0x80)

    def test_subnormal_carry(self):
        self.check("7/131072", "even", 0x04)
        self.check("1/65536", "even", 0x01)

    def test_overflow(self):
        self.check("61439", "even", 0x7b)
        self.check("61440", "even", 0x7c)
        self.check("-61440", "up", 0xfb)
        self.check("-57345", "down", 0xfc)
        self.check("100000", "zero", 0x7b)

    def test_bracket_order(self):
        c = convert(F, "-1.125", "even")
        self.assertEqual([i["value"] for i in c["bracket"]], ["-5/4", "-1"])
        self.assertEqual(c["error"], "1/8")
        self.assertTrue(c["tie"])

    def test_special_arithmetic(self):
        for op, a, b, mode, result in [
            ("add", 0x3c, 0xbc, "down", 0x80), ("add", 0x80, 0x80, "even", 0x80),
            ("mul", 0x80, 0xbc, "even", 0), ("div", 0x3c, 0x80, "even", 0xfc),
            ("div", 0, 0, "even", 0x7e), ("mul", 0, 0xfc, "even", 0x7e)
        ]:
            self.assertEqual(calculate(F, op, a, b, mode)["result"]["raw"], result)

    def test_invalid_inputs(self):
        for text in ("0x100", "0b2", "-1", "0102", "abc"):
            with self.assertRaises(ValueError):
                parse_bits(F, text)
        for text in ("1/0", "2e99999999", "1..2", ""):
            with self.assertRaises(ValueError):
                convert(F, text, "even")

    def test_infinite_divisor_rule(self):
        for a in (0, 0x80, 0x3c, 0xbc):
            for b in (0x7c, 0xfc):
                for mode in ("even", "zero", "up", "down"):
                    with self.subTest(a=a, b=b, mode=mode):
                        cert = calculate(F, "div", a, b, mode)
                        self.assertEqual(cert["result"]["raw"], (a ^ b) & 0x80)
                        self.assertEqual(cert.get("reason"), "infinite-divisor")
                        self.assertIsNone(cert["grid"])
                        self.assertIsNone(cert["bracket"])
                        self.assertIsNone(cert["error"])
