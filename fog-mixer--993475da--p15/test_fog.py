import copy
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import unittest

from fog_mixer import mix, saturation_kpa
from demo import run, transition

HERE = Path(__file__).resolve().parent

def stream(t, rh, flow):
    return {"temperature_c": t, "rh_percent": rh, "dry_flow_kg_s": flow}


def case(*streams, p=101.325):
    return {"pressure_kpa": p, "streams": list(streams)}


class MixerTests(unittest.TestCase):
    def setUp(self):
        self.fog = case(stream(5, 80, .5), stream(35, 80, .5))

    def test_saturation_primary_table_anchor(self):
        # IAPWS-IF97 Table 35, 300 K, 0.00353658941 MPa.
        self.assertAlmostEqual(saturation_kpa(26.85), 3.53658941, delta=6e-9)
        # Hand balance using the published saturation pressure.
        pressure = 101.325
        w = 0.621945 * 3.53658941 / (pressure - 3.53658941)
        result = mix(case(stream(26.85, 100, 3), stream(26.85, 100, 2)))
        self.assertEqual(result["outlet"]["phase"], "saturated")
        self.assertAlmostEqual(result["balance"]["water_in_kg_s"], 5*w, places=8)
        self.assertEqual(result["outlet"]["liquid_kg_s"], 0)

    def test_dry_air_closed_form(self):
        out = mix(case(stream(0, 0, 1), stream(60, 0, 2)))["outlet"]
        self.assertAlmostEqual(out["temperature_c"], 40)
        self.assertEqual(out["vapor_kg_kg_da"], 0)
        self.assertEqual(out["rh_percent"], 0)
        self.assertEqual(out["liquid_kg_s"], 0)

    def test_equal_temperature_moisture_averaging(self):
        out = mix(case(stream(30, 100, 2), stream(30, 0, 3)))["outlet"]
        w_hot = 0.621945 * saturation_kpa(30) / (101.325 - saturation_kpa(30))
        self.assertAlmostEqual(out["vapor_kg_kg_da"], 0.4*w_hot)
        self.assertAlmostEqual(out["temperature_c"], 30)
        self.assertLess(abs(out["rh_percent"] - 40), 2)
        self.assertGreater(out["rh_percent"], 40)
        self.assertEqual(out["phase"], "unsaturated")

    def test_fog_equilibrium_and_liquid_enthalpy(self):
        result = mix(self.fog)
        out, trial, b = result["outlet"], result["all_vapor_trial"], result["balance"]
        self.assertGreater(trial["rh_percent"], 110)
        self.assertEqual(out["phase"], "fog")
        self.assertAlmostEqual(out["temperature_c"], 21.478, delta=.002)
        self.assertAlmostEqual(out["liquid_kg_s"], .00048525, delta=1e-6)
        self.assertGreater(out["temperature_c"], trial["temperature_c"])
        self.assertEqual(out["rh_percent"], 100)
        self.assertGreater(out["liquid_enthalpy_kj_kg_da"], .04)
        self.assertLess(abs(b["enthalpy_residual_kw"]), 1e-10)
        self.assertLess(abs(b["water_residual_kg_s"]), 1e-14)

    def test_closed_valve_and_identical_inlets(self):
        for t, rh in [(0, 0), (0, 100), (60, 100), (23, 77)]:
            out = mix(case(stream(t, rh, .3), stream(t, rh, .9), stream(50, 100, 0)))["outlet"]
            self.assertAlmostEqual(out["temperature_c"], t)
            self.assertAlmostEqual(out["rh_percent"], rh)
            self.assertEqual(out["liquid_kg_s"], 0)

    def test_order_split_and_flow_scale(self):
        base = mix(self.fog)
        for multiplier in (.00001, 10000):
            transformed = case(stream(35, 80, .2*multiplier), stream(5, 80, .5*multiplier),
                               stream(35, 80, .3*multiplier))
            out = mix(transformed)["outlet"]
            self.assertAlmostEqual(base["outlet"]["temperature_c"], out["temperature_c"])
            self.assertAlmostEqual(base["outlet"]["vapor_kg_kg_da"], out["vapor_kg_kg_da"])
            self.assertAlmostEqual(base["outlet"]["liquid_kg_s"]*multiplier, out["liquid_kg_s"])

    def test_fog_boundaries_are_continuous(self):
        for left, right in [(0.09, .10), (.68, .69)]:
            x = transition(101.325, left, right)
            nearby = [run(x-eps, 101.325) for eps in (-1e-6, 1e-6)]
            self.assertEqual({r["phase"] for r in nearby}, {"fog", "unsaturated"})
            self.assertLess(max(r["liquid_g_kg_da"] for r in nearby), .00001)
            self.assertLess(abs(nearby[0]["outlet_temperature_c"] - nearby[1]["outlet_temperature_c"]), .0001)

    def test_random_multistream_physics(self):
        rng = random.Random(8242)
        for _ in range(600):
            p = rng.uniform(50, 120)
            streams = [stream(rng.uniform(0, 60), rng.uniform(0, 100), 10**rng.uniform(-3, 2))
                       for _ in range(rng.randint(2, 8))]
            result = mix(case(*streams, p=p))
            b, o = result["balance"], result["outlet"]
            self.assertLessEqual(abs(b["water_residual_kg_s"]), 1e-12 * max(1, b["water_in_kg_s"]))
            self.assertLessEqual(abs(b["enthalpy_residual_kw"]), 1e-12 * max(1, b["enthalpy_in_kw"]))
            t = o["temperature_c"]
            self.assertGreaterEqual(t, min(s["temperature_c"] for s in streams) - 1e-10)
            self.assertLessEqual(t, max(s["temperature_c"] for s in streams) + 1e-10)
            vapor = o["vapor_kg_kg_da"]
            actual_rh = 100*p*vapor / ((.621945+vapor)*saturation_kpa(t))
            self.assertAlmostEqual(actual_rh, o["rh_percent"], places=9)
            self.assertLessEqual(actual_rh, 100 + 1e-10)
            if o["liquid_kg_s"] > 0:
                self.assertAlmostEqual(actual_rh, 100, places=9)

    def test_ashrae_handbook_chart(self):
        result = mix(json.loads((HERE / "examples/air-handler.json").read_text()))
        self.assertAlmostEqual(result["outlet"]["temperature_c"], 19.5, delta=.2)
        self.assertEqual(result["outlet"]["phase"], "unsaturated")

    def test_invalid_inputs(self):
        bad = [None, {}, case(), case(stream(10, 50, 1)), case(stream(0, 0, 0), stream(60, 100, 0))]
        for key, value in [("temperature_c", -0.1), ("temperature_c", 61), ("rh_percent", -1),
                           ("rh_percent", 101), ("dry_flow_kg_s", -1), ("temperature_c", True),
                           ("rh_percent", math.nan), ("dry_flow_kg_s", math.inf), ("temperature_c", "30"),
                           ("dry_flow_kg_s", 10**600), ("rh", .8)]:
            altered = copy.deepcopy(self.fog)
            altered["streams"][0][key] = value
            bad.append(altered)
        for p in (0, 49.99, 121, 101325, float("inf")):
            bad.append(case(*self.fog["streams"], p=p))
        bad.append(case(stream(40, 100, 1e308), stream(40, 100, 1e308)))
        bad.append(case(stream(40, 100, 1e308), stream(40, 100, 0)))
        for item in bad:
            with self.subTest(case=item), self.assertRaises(ValueError):
                mix(item)

    def test_cli_files_stdin_and_errors(self):
        cmd = [sys.executable, str(HERE/"fog_mixer.py")]
        data = (HERE / "examples/rain-room.json").read_text()
        file = subprocess.run(cmd + [str(HERE/"examples/rain-room.json"), "--json"], capture_output=True, check=True)
        piped = subprocess.run(cmd + ["-", "--json"], input=data.encode(), capture_output=True, check=True)
        self.assertEqual(file.stdout, piped.stdout)
        self.assertEqual(json.loads(piped.stdout)["outlet"]["phase"], "fog")
        for text in ("[", "null", '{"pressure_kpa":50,"pressure_kpa":60,"streams":[]}'):
            failed = subprocess.run(cmd + ["-"], input=text, capture_output=True, text=True)
            self.assertEqual(failed.returncode, 2)
            self.assertFalse(failed.stdout)
            self.assertNotIn("Traceback", failed.stderr)


if __name__ == "__main__":
    unittest.main()
