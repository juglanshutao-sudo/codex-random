import csv
import io
import json
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dst_records import decode, FormatError
from preflight import inspect, main


def fixture(*hexes):
    return b"LA:HAND\r\x1a".ljust(512, b" ") + bytes.fromhex(" ".join(hexes))


class PreflightTests(unittest.TestCase):
    def cli(self, *args):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return main([str(a) for a in args])

    def test_weight_signs_both_axes_and_extremes(self):
        _, rows, _ = decode(fixture("a5 a5 27", "5a 5a 1b", "00 00 f3"))
        self.assertEqual([r.end for r in rows], [(121, 121), (0, 0), (0, 0)])

    def test_jump_excursion_with_return_and_disjoint_svg_stitches(self):
        # x goes 0 -> .1 -> 1.0 -> .1 -> .2; only travel exits a 1 mm hoop.
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            f = p / "tiny.dst"
            f.write_bytes(fixture("01 00 03", "04 00 83", "08 00 83", "01 00 03", "00 00 f3"))
            self.assertEqual(self.cli(f, "--hoop", 1, 1, "--out", p/"out"), 1)
            r = json.loads((p/"out/report.json").read_text())
            ev, = r["excursions"]
            self.assertEqual((ev["first_record"], ev["last_record"], ev["first_byte"]), (2, 3, 515))
            self.assertEqual((ev["first_command"], ev["max_excess_mm"], ev["sides"]), ("jump", .5, ["right"]))
            tree = ET.parse(p/"out/paths.svg")
            paths = tree.findall(".//{*}path")
            self.assertEqual([x.get("d") for x in paths],
                             ["M0,0 L0.1,0", "M0.1,0 L1,0 L0.1,0", "M0.1,0 L0.2,0"])

    def test_margin_half_tenth_and_origin_outside(self):
        r, _ = inspect(fixture("01 00 03", "00 00 f3"), "f", (3, 3), (0, 0), 1)
        self.assertEqual(r["working_box_mm"], [-.05, -.05, .05, .05])
        self.assertEqual(r["excursions"][0]["max_excess_mm"], .05)
        r, _ = inspect(fixture("00 00 f3"), "empty", (20, 20), (-10, 10), 0)
        self.assertEqual(r["geometry_status"], "inside")
        r, _ = inspect(fixture("00 00 f3"), "empty", (20, 20), (-11, 10), 0)
        self.assertEqual(r["excursions"][0]["sides"], ["left"])

    def test_control_displacements_and_sequin_state(self):
        _, rows, _ = decode(fixture("01 00 c3", "80 00 43", "40 00 83", "00 00 43", "00 00 83", "00 00 f3"))
        self.assertEqual([x.command for x in rows], ["color_change", "sequin_mode", "sequin_eject",
                                                     "sequin_mode", "jump", "end"])
        self.assertEqual([x.block for x in rows], [1, 2, 2, 2, 2, 2])
        self.assertEqual([x.end for x in rows[:3]], [(1, 0), (1, 1), (1, 0)])

    def test_header_disagreements_and_tail_are_visible(self):
        data = b"LA:DIFF\r+X:999\rCO:garbled\r\x1a".ljust(512, b" ") + bytes.fromhex("0000f3beef")
        r, _ = inspect(data, "f", (10, 10), (0, 0), 0)
        self.assertEqual(r["geometry_status"], "inside")
        self.assertEqual(r["tail_bytes"], 2)
        self.assertEqual(len(r["notes"]), 3)
        self.assertEqual(decode(fixture("0000f31a"))[2], b"\x1a")

    def test_bad_files_and_no_partial_publication(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            for bad in [b"", b" "*512, fixture("0100"), fixture("000003"), fixture("000000"),
                        fixture("030003"), fixture("c00003"), fixture("0100f3")]:
                with self.subTest(bad=bad[-5:]):
                    with self.assertRaises(FormatError):
                        decode(bad)
                    (p/"bad").write_bytes(bad)
                    self.assertEqual(self.cli(p/"bad", "--hoop", 20, 20, "--out", p/"out"), 2)
                    self.assertFalse((p/"out").exists())

    def test_public_star_sparse_checkpoints_exports_and_reopen(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/"placed"
            star = ROOT/"examples/Star.DST"
            args = star, "--hoop", 65, 65, "--margin", 1, "--place", 4, 2, "--out", out
            self.assertEqual(self.cli(*args), 1)
            previous = {p.name: p.read_bytes() for p in out.iterdir()}
            self.assertEqual(self.cli(*args), 2)
            self.assertEqual(previous, {p.name: p.read_bytes() for p in out.iterdir()})
            r = json.loads((out/"report.json").read_text())
            self.assertEqual(r["counts"], dict(stitch=2550, jump=15, end=1, color_change=1))
            self.assertEqual(r["outside_record_count"], 41)
            self.assertEqual(len(r["excursions"]), 3)
            with (out/"records.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 2567)
            self.assertEqual(rows[2009]["byte_offset"], "6539")
            self.assertEqual(rows[2009]["to_y_mm"], "31.6")
            self.assertEqual(rows[2009]["hex"], star.read_bytes()[6539:6542].hex())
            self.assertEqual([x.get("id") for x in ET.parse(out/"paths.svg").findall(".//{*}g")],
                             ["block-1", "block-2"])
            self.assertEqual(self.cli(star, "--hoop", 65, 65, "--margin", 1, "--out", Path(d)/"center"), 0)

    def test_dimension_errors(self):
        with tempfile.TemporaryDirectory() as d:
            for dims in [("NaN", "2"), ("0.10000000000000000000000000001", "2"), ("0.01", "2"), ("-1", "3"), ("1", "1", "--margin", ".5")]:
                with self.subTest(dims=dims):
                    with self.assertRaises(SystemExit) as exc:
                        self.cli("ignored.dst", "--hoop", *dims, "--out", Path(d)/"dest")
                    self.assertEqual(exc.exception.code, 2)
                    self.assertFalse((Path(d)/"dest").exists())


if __name__ == "__main__":
    unittest.main()
