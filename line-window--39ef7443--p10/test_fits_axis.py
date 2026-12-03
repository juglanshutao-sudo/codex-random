import json
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from line_window import analyze, load_json

ROOT = Path(__file__).resolve().parent
EX = ROOT / "examples"


def config(name):
    return load_json(EX / (name+"-fits.json"))


class FitsTests(unittest.TestCase):
    def test_real_header_and_full_channel_identity(self):
        for name in ("3c353", "hi4pi"):
            orig = analyze(load_json(EX/(name+".json")))
            r = analyze(config(name), EX)
            self.assertEqual(orig["order"], r["order"])
            self.assertEqual(r["provenance"]["wcs"], "primary")
            self.assertEqual(len(r["channels"]), 19)
            for old, new in zip(orig["channels"], r["channels"]):
                self.assertEqual(old["native_channels_1_based"], new["native_channels_1_based"])
                self.assertLess(max(abs(a-b) for a,b in zip(old["hz"],new["hz"])), Decimal("1e-7"))
            # Submit native edges in the opposite direction and check the physical bin and original ID.
            conf = config(name)
            sel = conf["fits"]
            sel["channels" if name == "hi4pi" else "edge_indices"].reverse()
            opposite = analyze(conf, EX)
            self.assertEqual(opposite["order"], "ascending")
            for fwd, rev in zip(r["channels"], reversed(opposite["channels"])):
                for key in ("native_channels_1_based","hz","fractions"):
                    self.assertEqual(fwd[key], rev[key])
        self.assertEqual(analyze(config("3c353"), EX)["channels"][7]["native_channels_1_based"], [34,36])
        self.assertEqual(analyze(config("hi4pi"), EX)["channels"][6]["native_channels_1_based"], [222,222])

    def test_binary_header_blocks_and_filename_override(self):
        listing = (EX/"headers"/"hi4pi.hdr").read_text().splitlines()
        cards = [f'{s:<80}' for s in listing]
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)/"obs.fits"
            path.write_bytes("".join(cards).ljust(2880).encode("ascii"))
            r = analyze(config("hi4pi"), EX, path)
            self.assertEqual(r["provenance"]["digest_scope"], "primary-header-blocks")
            self.assertEqual(r["channels"], analyze(config("hi4pi"), EX)["channels"])
            path.write_bytes(b"SIMPLE  = T")
            with self.assertRaisesRegex(ValueError,"incomplete"):
                analyze(config("hi4pi"), EX, path)

    def test_selection_failure_cases(self):
        for options in ({"channels":[0,1]}, {"channels":[1,451]}, {"edge_indices":[2,3,2]},
                        {"edge_indices":[0,1],"channels":[1,1]}, {"edge_indices":[True,4]},
                        {"channels":[1.5,1]}, {"counts":[3,4]}):
            d = config("hi4pi")
            d["fits"].pop("channels")
            d["fits"].update(options)
            with self.subTest(options=options), self.assertRaises(ValueError):
                analyze(d, EX)

    def test_reject_unsupported_wcs(self):
        seed = (EX/"headers"/"hi4pi.hdr").read_text()
        cases = {
            "frame": seed.replace("'LSRK'","'BARYCENT'"),
            "unknown frame": seed.replace("'LSRK'","'TBD'"),
            "nonlinear velocity": seed.replace("'VRAD'","'VOPT-F2W'"),
            "CD matrix": seed.replace("END","CD3_3   = 1\nEND"),
            "spectral coupling": seed.replace("END","PC3_1   = .01\nEND"),
            "duplicate": seed.replace("END","RESTFRQ = 2\nEND"),
            "old matrix": seed.replace("END","PC003003= 2\nEND"),
            "distortion": seed.replace("END","CPDIS3  = 'LOOKUP'\nEND"),
            "unit": seed.replace("'m/s'","'Hz'"),
            "zero increment": seed.replace("2670.899035984071","0"),
            "inconsistent rest": seed.replace("END","RESTFREQ= 12\nEND"),
            "missing unit": "\n".join(s for s in seed.splitlines() if not s.startswith("CUNIT")),
        }
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)/"test.hdr"
            for name, text in cases.items():
                p.write_text(text)
                with self.subTest(case=name), self.assertRaises(ValueError):
                    analyze(config("hi4pi"), EX, p)

    def test_old_mappings_checked(self):
        data = load_json(EX/"hi4pi.json")
        data["provenance"]["native_fits_channels_1_based"] = [216,217]
        with self.assertRaisesRegex(ValueError, "number of displayed channels"):
            analyze(data)
        data = load_json(EX/"3c353.json")
        data["provenance"]["native_edge_indices_descending"].reverse()
        with self.assertRaisesRegex(ValueError, "ascending"):
            analyze(data)

    def test_cli_rejects_conflicting_axis(self):
        d = config("3c353")
        d["rest_hz"] = 1
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)/"case.json"
            path.write_text(json.dumps(d))
            r = subprocess.run([sys.executable,str(ROOT/"line_window.py"), str(path)],
                               capture_output=True,text=True)
            self.assertEqual(r.returncode,2)
            self.assertFalse(r.stdout)
            self.assertIn("fits supplies",r.stderr)
