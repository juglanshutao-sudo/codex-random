import json
import random
import subprocess
import sys
import unittest

from crate_ai import GS, CSET82, ScanError, parse


def inspect(source, required=()):
    return parse(source, 2026, required)


class DecoderTests(unittest.TestCase):
    def error(self, source, code, span, required=()):
        with self.assertRaises(ScanError) as caught:
            inspect(source, required)
        self.assertEqual(caught.exception.detail["code"], code)
        self.assertEqual(caught.exception.detail["span"], list(span))

    def test_real_codes(self):
        for ai, value in [("00", "006141411234567890"), ("01", "09520123456788"),
                          ("02", "06400001111196")]:
            with self.subTest(ai):
                self.assertEqual(inspect(ai+value)["fields"][0]["value"], value)
                self.error(ai+value[:-1]+"3", "check_digit", (len(value)+1,len(value)+2))

    def test_dates(self):
        self.assertEqual(inspect("(15)280200")["fields"][0]["interpreted"],
                         {"date":"2028-02-29", "precision":"month"})
        for ai in ["11", "13", "15", "16", "17"]:
            self.error("]C1"+ai+"270229", "day", (9,11))
            self.error("("+ai+")271300", "month", (6,8))
        self.assertEqual(inspect("17760101")["fields"][0]["interpreted"]["date"], "2076-01-01")
        self.assertEqual(inspect("17770101")["fields"][0]["interpreted"]["date"], "1977-01-01")

    def test_offsets_and_escapes(self):
        label = r"(10)X\(01\)(37)0001"
        report = inspect(label)
        self.assertEqual(report["fields"][0]["value"], "X(01)")
        self.assertEqual(report["fields"][0]["value_span"], [4,11])
        self.assertEqual(report["fields"][1]["interpreted"], 1)
        self.assertEqual(report["fields"][1]["value"], "0001")
        self.assertEqual(inspect(report["scan"])["bracketed"], label)
        self.error(r"(10)A\(B😀", "character", (8,9))
        self.error(r"(10)A\x", "escape", (5,7))

    def test_variants_and_lengths(self):
        for prefix in ["", "]C1", "]d2", "]Q3"]:
            report = inspect(prefix+"10"+"A"*20+GS+"30"+"0"*8)
            self.assertEqual(report["aim"], prefix)
            self.assertEqual(report["fields"][1]["value_span"], [25+len(prefix),33+len(prefix)])
        self.error("(37)123456789", "long_value", (12,13))
        self.error("(21)", "short_value", (4,4))
        self.error("0105"+GS+"103", "short_value", (4,4))
        self.error("(10)ABC(99)123", "unknown_ai", (8,10))
        self.error("]C099", "symbology", (0,3))
        self.error("]C1", "empty", (3,3))
        self.error("10X"+GS+GS+"37", "unexpected_gs", (4,5))
        self.error("30２", "character", (2,3))
        self.error("10 ", "character", (2,3))

    def test_separator_loss_requires_expectation(self):
        self.assertEqual(len(inspect("10ABC3712")["fields"]), 1)
        self.error("10ABC3712", "missing_ai", (9,9), ["37"])
        raw = "17260131"+GS+"10ABC"+GS+"3712"+GS
        report = inspect(raw)
        self.assertEqual(report["scan"], "1726013110ABC"+GS+"3712")
        self.assertEqual([w["span"] for w in report["warnings"]], [[8,9],[19,20]])

    def test_round_trip(self):
        rng = random.Random(4820)
        alphabet = sorted(CSET82)
        for i in range(150):
            batch = "".join(rng.choices(alphabet, k=rng.randint(1,20)))
            source = "]C110"+batch+GS+"37003617260228"
            # A variable-length count must terminate before the date.
            source = source.replace("37003617260228", "370036"+GS+"17260228")
            decoded = inspect(source)
            reopened = inspect(decoded["bracketed"])
            self.assertEqual(reopened["scan"], source[3:])
            self.assertEqual([f["value"] for f in reopened["fields"]], [batch,"0036","260228"])

    def test_stdin_io(self):
        def cli(cmd, data):
            return subprocess.run([sys.executable, "-B", "crate_ai.py", cmd, "--year", "2026"],
                                  capture_output=True, input=data)
        raw = b"10LOT\x1d370004"
        self.assertEqual(cli("encode", b"(10)LOT(37)0004\r\n").stdout, raw)
        self.assertEqual(cli("bracket", raw).stdout, b"(10)LOT(37)0004\n")
        damaged = cli("inspect", b"10\xff")
        self.assertEqual(damaged.returncode, 2)
        self.assertEqual(json.loads(damaged.stderr)["error"]["byte_span"], [2,3])


if __name__ == "__main__":
    unittest.main()
