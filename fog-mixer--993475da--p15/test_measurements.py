import copy
import json
import math
from pathlib import Path
import unittest

from fog_mixer import mix, report

HERE = Path(__file__).resolve().parent


class MeasuredInputTests(unittest.TestCase):
    def setUp(self):
        self.case = json.loads((HERE/"examples/handbook-measured.json").read_text())

    def test_chart_example_direct_measurements(self):
        result = mix(self.case)
        for row, expected in zip(result["normalized_inlets"], (0.789, 0.858)):
            self.assertAlmostEqual(row["specific_volume_m3_kg_da"], expected, delta=.001)
        self.assertAlmostEqual(result["outlet"]["temperature_c"], 19.5, delta=.2)
        self.assertAlmostEqual(result["outlet"]["wet_bulb_c"], 14.6, delta=.1)
        self.assertAlmostEqual(result["outlet"]["wet_bulb_c"], 14.56178, delta=.002)
        self.assertLess(abs(result["balance"]["enthalpy_residual_kw"]), 1e-10)

    def test_mixed_flow_units_and_closed_volume(self):
        original = mix(self.case)
        updated = copy.deepcopy(self.case)
        updated["streams"][0].pop("volume_flow_m3_s")
        updated["streams"][0]["dry_flow_kg_s"] = original["normalized_inlets"][0]["dry_flow_kg_s"]
        updated["streams"].append({"temperature_c": 60, "rh_percent": 100, "volume_flow_m3_s": 0})
        self.assertEqual(mix(updated)["outlet"], original["outlet"])

    def test_low_wet_bulb_preserves_other_outputs(self):
        case = {"pressure_kpa": 101.325, "streams": [
            {"temperature_c": 0, "rh_percent": 0, "volume_flow_m3_s": 1} for _ in range(2)]}
        out = mix(case)["outlet"]
        self.assertEqual(out["temperature_c"], 0)
        self.assertEqual(out["wet_bulb_status"], "below_liquid_range")
        self.assertIsNone(out["wet_bulb_c"])
        self.assertIn("below 0", report(mix(case)))
        case["streams"] = [{"temperature_c": 3, "wet_bulb_c": 0, "volume_flow_m3_s": 1} for _ in range(2)]
        self.assertAlmostEqual(mix(case)["outlet"]["wet_bulb_c"], 0, places=11)

    def test_saturated_wet_bulb_and_fog(self):
        for t in (0, 20, 60):
            streams = [{"temperature_c": t, "wet_bulb_c": t, "volume_flow_m3_s": q} for q in (.1, 1)]
            out = mix({"pressure_kpa": 50, "streams": streams})["outlet"]
            self.assertEqual(out["phase"], "saturated")
            self.assertAlmostEqual(out["wet_bulb_c"], t)
        out = mix(json.loads((HERE/"examples/rain-room.json").read_text()))["outlet"]
        self.assertEqual(out["wet_bulb_c"], out["temperature_c"])

    def test_exclusive_fields_and_impossible_psychrometers(self):
        for update in ({"rh_percent": 90}, {"dry_flow_kg_s": 2}, {"wet_bulb_c": 5},
                       {"wet_bulb_c": -1}, {"wet_bulb_c": True}, {"wet_bulb_c": math.nan},
                       {"temperature_c": 50, "wet_bulb_c": 0}, {"volume_flow_m3_s": -1},
                       {"volume_flow_m3_s": math.inf}, {"volume_flow_m3_s": "2"}):
            altered = copy.deepcopy(self.case)
            altered["streams"][0].update(update)
            with self.subTest(update=update), self.assertRaisesRegex(ValueError, r"streams\[0\]"):
                mix(altered)
        for field in ("wet_bulb_c", "volume_flow_m3_s"):
            altered = copy.deepcopy(self.case)
            del altered["streams"][0][field]
            with self.assertRaisesRegex(ValueError, r"streams\[0\]"):
                mix(altered)

    def test_precision_near_fog_onset(self):
        case = json.loads((HERE/"examples/rain-room.json").read_text())
        for s, m in zip(case["streams"], (.9061, .0939)):
            s["dry_flow_kg_s"] = m
        result = mix(case)
        self.assertEqual(result["outlet"]["phase"], "unsaturated")
        self.assertLess(result["all_vapor_trial"]["rh_percent"], 100)
        self.assertIn("Near saturation", report(result))
