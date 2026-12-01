import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

EXAMPLES = Path(__file__).parent / "examples"


def sample(role, body, unit="METRIC"):
    return (
        "M48\n; FORMAT={-:-/ absolute / metric / decimal}\n"
        f"; #@! TF.FileFunction,{'Plated' if role == 'PTH' else 'NonPlated'},1,2,{role}\n"
        f"FMAT,2\n{unit}\nT1C1.000\n%\nG90\nG05\nT1\n{body}\nM30\n"
    )


class RegisterTests(unittest.TestCase):
    def setUp(self):
        import drill_register as register
        self.r = register

    def parse_example(self, role, folder=EXAMPLES):
        return self.r.parse((folder / f"alignment-{role}.drl").read_text(), role)

    def test_actual_kicad_alternate_slots(self):
        report = self.r.audit(self.parse_example("PTH"), self.parse_example("NPTH"))
        self.assertEqual(report["counts"], {"PTH": {"hole": 1, "slot": 1}, "NPTH": {"hole": 1, "slot": 1}})
        self.assertEqual(report["bounds_mm"], [19.5, -39.6, 30.25, -29.5])
        self.assertEqual(report["findings"], [])
        self.assertTrue(any(item["end_mm"] == [24.0, -31.4] for item in report["features"]))

    def test_routed_inch_slots(self):
        folder = EXAMPLES / "route-inch"
        report = self.r.audit(self.parse_example("PTH", folder), self.parse_example("NPTH", folder))
        slot = next(item for item in report["features"] if item["role"] == "PTH" and item["kind"] == "slot")
        self.assertAlmostEqual(slot["diameter_mm"], 0.8001)
        self.assertAlmostEqual(slot["end_mm"][1], -31.39948)

    def test_reverse_slot_detected_as_same_across_roles(self):
        pth = self.r.parse(sample("PTH", "X1.0Y2.0G85X4.0Y2.0"), "PTH")
        npth = self.r.parse(sample("NPTH", "X4.0Y2.0G85X1.0Y2.0"), "NPTH")
        report = self.r.audit(pth, npth)
        self.assertEqual([item["code"] for item in report["findings"]], ["role-conflict"])

    def test_crossing_and_tangent_capsules(self):
        pth = self.r.parse(sample("PTH", "X0.0Y0.0G85X4.0Y0.0"), "PTH")
        npth = self.r.parse(sample("NPTH", "X2.0Y-2.0G85X2.0Y2.0\nX0.0Y1.0"), "NPTH")
        report = self.r.audit(pth, npth)
        self.assertIn("overlap", [item["code"] for item in report["findings"]])
        self.assertIn("touching", [item["code"] for item in report["findings"]])

    def test_nominal_contact_is_exact_independently_of_direction(self):
        pth = self.r.parse(sample("PTH", "X0.0Y0.0"), "PTH")
        for xy, expected in [
            ("X1.0000000001Y0.0", None), ("X0.6000000001Y0.8", None),
            ("X1.0Y0.0", "touching"), ("X0.6Y0.8", "touching"),
            ("X0.9999999999Y0.0", "overlap"), ("X0.5999999999Y0.8", "overlap"),
        ]:
            with self.subTest(xy=xy):
                npth = self.r.parse(sample("NPTH", xy), "NPTH")
                findings = self.r.audit(pth, npth)["findings"]
                self.assertEqual([item["code"] for item in findings], [expected] if expected else [])
                if expected == "overlap":
                    self.assertLess(findings[0]["nominal_clearance_mm"], 0)

    def test_clearance_checks_outside_cut_bounds_and_at_threshold(self):
        from decimal import Decimal

        pth = self.r.parse(sample("PTH", "X0.0Y0.0"), "PTH")
        for xy, expected in [
            ("X1.1Y0.0", "below-minimum-clearance"), ("X0.66Y0.88", "below-minimum-clearance"),
            ("X1.2Y0.0", None), ("X0.72Y0.96", None), ("X1.3Y0.0", None),
        ]:
            with self.subTest(xy=xy):
                npth = self.r.parse(sample("NPTH", xy), "NPTH")
                findings = self.r.audit(pth, npth, Decimal("0.2"))["findings"]
                self.assertEqual([item["code"] for item in findings], [expected] if expected else [])
                if expected:
                    self.assertAlmostEqual(findings[0]["nominal_clearance_mm"], 0.1)

    def test_fails_closed_on_ambiguous_or_mismatched_input(self):
        for role, data in (
            ("PTH", sample("NPTH", "X1.0Y2.0")),
            ("PTH", sample("PTH", "X1000Y2000").replace(" / decimal", " / suppress leading zeros")),
            ("PTH", sample("PTH", "T3\nX1.0Y2.0")),
            ("PTH", sample("PTH", "G91\nX1.0Y2.0")),
            ("PTH", sample("PTH", "G00X1.0Y1.0\nM15")),
        ):
            with self.subTest(data=data), self.assertRaises(self.r.ParseError):
                self.r.parse(data, role)

    def test_header_format_unit_disagreement_is_rejected(self):
        bad = sample("PTH", "X1.0Y2.0").replace("\nMETRIC\n", "\nINCH\n")
        with self.assertRaisesRegex(self.r.ParseError, "unit"):
            self.r.parse(bad, "PTH")

    def test_minimal_header_and_empty_board(self):
        empty = "M48\nMETRIC\n%\nG90\nG05\nM30\n"
        pth = self.r.parse(empty, "PTH")
        npth = self.r.parse(empty, "NPTH")
        report = self.r.audit(pth, npth)
        self.assertIsNone(report["bounds_mm"])
        self.assertFalse(report["sources"]["PTH"]["role_verified"])
        self.assertIsNotNone(ET.fromstring(self.r.svg(report)).get("viewBox"))

    def test_end_to_end_report_and_svg(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "audit"
            result = subprocess.run(
                [sys.executable, str(EXAMPLES.parent / "drill_register.py"), "--pth", str(EXAMPLES / "alignment-PTH.drl"),
                 "--npth", str(EXAMPLES / "alignment-NPTH.drl"), "--out", str(out)],
                capture_output=True, text=True, check=True,
            )
            self.assertIn("0 finding", result.stdout)
            self.assertEqual(len(json.loads(out.with_suffix(".json").read_text())["features"]), 4)
            root = ET.parse(out.with_suffix(".svg")).getroot()
            self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")
            self.assertEqual(len(root.findall(".//{*}circle")) + len(root.findall(".//{*}line")), 4)


    def test_clearance_cli_reports_findings_and_preserves_exit_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "audit"
            command = [
                sys.executable, str(EXAMPLES.parent / "drill_register.py"),
                "--pth", str(EXAMPLES / "alignment-PTH.drl"), "--npth", str(EXAMPLES / "alignment-NPTH.drl"),
                "--out", str(output), "--fail-on-findings", "--minimum-clearance-mm",
            ]
            invalid = subprocess.run(command + ["NaN"], capture_output=True, text=True)
            self.assertEqual(invalid.returncode, 1)
            self.assertFalse(output.with_suffix(".json").exists())
            result = subprocess.run(command + ["4"], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            data = json.loads(output.with_suffix(".json").read_text())
            self.assertEqual(data["minimum_clearance_mm"], 4)
            self.assertIn("below-minimum-clearance", [item["code"] for item in data["findings"]])
            self.assertTrue(output.with_suffix(".svg").is_file())


if __name__ == "__main__":
    unittest.main()
