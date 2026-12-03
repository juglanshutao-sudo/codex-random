import copy
import json
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path

from line_window import C, InputError, analyze

ROOT = Path(__file__).resolve().parent


def example():
    return {
        "line": "test", "rest_hz": 100_000_000_000,
        "axis": {"edges": [85, 89, 90, 92, 100], "unit": "GHz", "frame": "LSRK"},
        "windows": [{"name": k, "km_s": [C*D(".1"), C*D(".11")], "convention": k, "frame": "LSRK"}
                    for k in ("radio", "optical", "relativistic")],
    }


class TestWindows(unittest.TestCase):
    def test_astropy_reference(self):
        ref = json.loads((ROOT / "evidence/v0-oracle.json").read_text())["rows"]
        result = analyze(example())
        for row in ref:
            got = result["windows"][row["convention"]]["hz"]
            for hz, ghz in zip(got, row["bounds_ghz"]):
                self.assertLess(abs(float(hz)/(ghz*1e9)-1), 2e-14)

    def test_exact_edge_and_partial(self):
        ch = analyze(example())["channels"]
        self.assertEqual([r["fractions"]["radio"] for r in ch], [0,1,0,0])
        self.assertGreater(ch[2]["fractions"]["optical"], 0)
        self.assertLess(ch[2]["fractions"]["optical"], 1)
        self.assertEqual(ch[0]["disputed"], False)
        self.assertTrue(ch[1]["disputed"])

    def test_physical_order_invariance(self):
        data = example()
        a = analyze(data)
        data["axis"]["edges"].reverse()
        b = analyze(data)
        self.assertEqual(b["order"], "descending")
        for i, row in enumerate(a["channels"]):
            other = b["channels"][-i-1]
            self.assertEqual(row["hz"], other["hz"])
            self.assertEqual(row["fractions"], other["fractions"])

    def test_band_clipping_and_disjoint(self):
        data = example()
        data["axis"]["edges"] = [89, D("89.5")]
        s = analyze(data)["windows"]
        self.assertEqual(s["radio"]["in_band_fraction"], D(".5"))
        self.assertEqual(s["optical"]["in_band_fraction"], 0)
        for spec in data["windows"]:
            spec["km_s"] = [-100, -50]
        self.assertTrue(all(v["in_band_hz"] == 0 for v in analyze(data)["windows"].values()))

    def test_source_examples_conserve_frequency_measure(self):
        for filename in ("3c353.json","hi4pi.json"):
            inp = json.loads((ROOT / "examples" / filename).read_text(), parse_float=D)
            r = analyze(inp)
            for name, w in r["windows"].items():
                observed = sum((row["hz"][1]-row["hz"][0])*row["fractions"][name] for row in r["channels"])
                self.assertLess(abs(w["in_band_hz"]-observed), D("1e-17"))

    def test_reject_frame_mismatch_unknown_and_duplicates(self):
        for field, val in (("frame","BARYCENT"),("frame","UNSPECIFIED"),("name","optical"),
                           ("convention","opt"),("km_s",[2,2]),("km_s",[3,2])):
            d = example()
            d["windows"][0][field] = val
            with self.subTest(field=field, value=val), self.assertRaises(InputError):
                analyze(d)

    def test_reject_bad_axis_or_rest(self):
        for edges in ([],[1],[0,1],[-1,1],[2,2],[1,3,2],[True,2],["1",2],[D("NaN"),2]):
            d = example()
            d["axis"]["edges"] = edges
            with self.subTest(edges=edges), self.assertRaises(InputError):
                analyze(d)
        for rest in (None, True, 0, -1):
            d = example()
            d["rest_hz"] = rest
            with self.assertRaises(InputError):
                analyze(d)

    def test_convention_domains(self):
        for k, bounds in (("radio", [0,C]), ("optical", [-C,1]),
                          ("relativistic", [-C,0]), ("relativistic", [0,C])):
            d = example()
            w = d["windows"][0]
            d["windows"] = [w]
            w.update(convention=k, km_s=bounds)
            with self.assertRaises(InputError):
                analyze(d)
        # Coordinate values can exceed c for optical redshift or lie below -c for radio.
        for k, bounds in (("optical",[2*C,3*C]),("radio",[-3*C,-2*C])):
            d = example()
            w = copy.deepcopy(d["windows"][0])
            w.update(convention=k, km_s=bounds)
            d["windows"] = [w]
            self.assertGreater(analyze(d)["windows"]["radio"]["hz"][0], 0)

    def test_units(self):
        data = example()
        ref = analyze(data)["channels"]
        data["axis"]["unit"] = "MHz"
        data["axis"]["edges"] = [v * 1000 for v in data["axis"]["edges"]]
        self.assertEqual(analyze(data)["channels"], ref)

    def test_cli_and_failure(self):
        args = [sys.executable,str(ROOT / "line_window.py")]
        ok = subprocess.run(args+[str(ROOT/"examples/hi4pi.json"),"--json"], capture_output=True, check=True)
        self.assertEqual(len(json.loads(ok.stdout)["channels"]), 19)
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)/"invalid.json"
            p.write_text('{"line":')
            fail = subprocess.run(args+[str(p)], capture_output=True)
            self.assertEqual(fail.returncode, 2)
            self.assertFalse(fail.stdout)


if __name__ == "__main__":
    unittest.main()
