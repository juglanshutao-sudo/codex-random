import json
import unittest
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory

from line_window import InputError, analyze, load_json, render_json

BASE = '''{"line":"test","rest_hz":1000000000.0000000001,
"axis":{"frame":"LSRK","unit":"Hz","edges":[1000000000.0000000000,1000000000.0000000001,1000000000.0000000002]},
"windows":[{"name":"w","frame":"LSRK","convention":"radio","km_s":[-1,0]}]}'''


def parse_input(raw):
    with TemporaryDirectory() as td:
        p = Path(td) / "case.json"
        p.write_text(raw)
        return load_json(p)


class PrecisionTests(unittest.TestCase):
    def test_report_decimals_round_trip(self):
        report = analyze(parse_input(BASE))
        parsed = json.loads(render_json(report), parse_float=D, parse_int=D)
        self.assertEqual(parsed, report)
        for row in parsed["channels"]:
            self.assertEqual(row["hz"][1]-row["hz"][0], D("1e-10"))
        for delta in (D("1e-20"), D("1e-40")):
            # Build at full precision independent of the caller's Decimal context.
            other = D("0.5" + "0"*(-delta.adjusted()-2) + "1")
            parsed = json.loads(render_json({"w": [D(".5"), other]}), parse_float=D)
            self.assertEqual(parsed["w"][1]-parsed["w"][0], delta)

    def test_duplicate_keys_at_multiple_depths(self):
        for key, raw in (("frame", BASE.replace('"frame":"LSRK"', '"frame":"BARYCENT","frame":"LSRK"',1)),
                         ("unit", BASE.replace('"unit":"Hz"', '"unit":"GHz","unit":"Hz"')),
                         ("rest_hz", BASE.replace('"rest_hz":','"rest_hz":1,"rest_hz":')),
                         ("frame",BASE.replace('"name":"w"', '"name":"w","frame":"BARYCENT"'))):
            with self.subTest(key=key), self.assertRaisesRegex(InputError, f"duplicate JSON field '{key}'"):
                parse_input(raw)

    def test_nonstandard_json_constants(self):
        with self.assertRaisesRegex(InputError, "numeric token"):
            parse_input(BASE.replace('"line":"test"','"foo":NaN,"line":"test"'))
