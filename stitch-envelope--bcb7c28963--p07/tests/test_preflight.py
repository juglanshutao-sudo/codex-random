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

    def test_corner_jump_splits_and_exports_exact_crossings(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/"corner"
            self.assertEqual(self.cli(ROOT/"examples/edge-corner.dst", "--hoop", 80, 80,
                                      "--place", 40.2, 39.6, "--out", out), 1)
            report = json.loads((out/"report.json").read_text())
            left, right = report["excursions"]
            self.assertEqual([left["sides"], right["sides"]], [["right"], ["top"]])
            self.assertEqual((left["first_t"], left["last_t"], right["first_t"]), ("0", "1/3", "2/3"))
            self.assertEqual(left["last_position_mm"], [40, 39.8])
            self.assertEqual(right["first_outside_endpoint_mm"], [39.6, 40.2])
            self.assertEqual([left["first_record"], right["first_record"]], [1, 1])
            self.assertEqual(report["outside_record_count"], 2)  # jump plus stationary END
            markers = ET.parse(out/"paths.svg").findall("./{*}circle")
            markers_xy = [[float(m.get("cx")), -float(m.get("cy"))] for m in markers]
            self.assertEqual(markers_xy, [left["first_position_mm"], right["first_position_mm"]])
            self.assertEqual(markers_xy, [[40.2, 39.6], [39.8, 40]])

    def test_horizontal_crossing_tangent_and_fully_outside(self):
        cases = [
            ((2, 20), (2, 0), fixture("08 00 83", "00 00 f3"), [["right"], ["left"]]),
            ((20, 20), (13, 7), fixture("28 41 83", "00 00 f3"), [["right"], ["top"]]),
            ((20, 20), (16, 10), fixture("28 41 83", "00 00 f3"), [["right", "top"]]),
        ]
        for size, place, data, sides in cases:
            with self.subTest(place=place):
                report, _ = inspect(data, "jump", size, place, 0)
                self.assertEqual([e["sides"] for e in report["excursions"]], sides)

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

    def test_true_bounds_center_vs_origin_on_shamrock(self):
        with tempfile.TemporaryDirectory() as d:
            f = ROOT/"examples/shamrockin.dst"
            outputs = {}
            for anchor, status in (("origin", 1), ("bounds-center", 0)):
                out = Path(d)/anchor
                self.assertEqual(self.cli(f, "--hoop", 50, 50, "--anchor", anchor, "--out", out), status)
                outputs[anchor] = json.loads((out/"report.json").read_text())
            a, b = outputs.values()
            self.assertEqual(a["placement_comparison"], b["placement_comparison"])
            self.assertEqual(a["placement_mm"], [0, 0])
            self.assertEqual(b["placement_mm"], [-.05, -3.85])
            self.assertEqual(b["placed_box_mm"], [-24.95, -24.65, 24.95, 24.65])
            self.assertEqual(b["placement_comparison"]["origin"]["min_clearance_mm"], -3.5)
            self.assertEqual(b["placement_comparison"]["bounds-center"]["min_clearance_mm"], .05)
            self.assertEqual(b["blocks"], a["blocks"])
            self.assertEqual(b["counts"], a["counts"])
            with (Path(d)/"bounds-center/records.csv").open() as stream:
                row = next(csv.DictReader(stream))
            self.assertEqual((float(row["from_x_mm"]), float(row["from_y_mm"])), (-.05, -3.85))

    def test_anchor_alignment_uses_entire_travel_and_respects_requested_offset(self):
        # The only motion is a jump 0.9 mm to the right. Bounds centre is 0.45 mm.
        data = fixture("04 00 83", "00 00 f3")
        r, _ = inspect(data, "moves", (20, 20), (3, -1), 1, "bounds-center")
        self.assertEqual(r["placement_mm"], [-.15, -.1])
        self.assertEqual(r["placed_box_mm"], [-.15, -.1, .75, -.1])
        self.assertEqual(r["anchor_target_mm"], [.3, -.1])
        self.assertEqual(r["placement_comparison"]["bounds-center"]["edge_clearance_mm"],
                         {"left": .75, "bottom": .8, "right": .15, "top": 1})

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
