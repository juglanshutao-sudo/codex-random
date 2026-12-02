"""Exercise real commands and input/output boundaries. Run from project root."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/studio.json"


class Balance(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.file = Path(self.tmp.name) / "workbook.json"
        self.book = json.loads(EXAMPLE.read_text())

    def invoke(self, *args, error=None, raw=None):
        self.file.write_text(raw if raw is not None else json.dumps(self.book))
        before = self.file.read_bytes()
        cmd = [sys.executable, "-B", str(ROOT / "glaze.py"), str(self.file), *args, "--json"]
        out = subprocess.run(cmd, text=True, capture_output=True, check=False)
        self.assertEqual(before, self.file.read_bytes())
        if error:
            self.assertEqual(2, out.returncode)
            self.assertIn(error, out.stderr)
            self.assertNotIn("Traceback", out.stderr)
            self.assertFalse(out.stdout)
            return
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def test_published_example(self):
        r = self.invoke("textbook")["results"][0]
        self.assertAlmostEqual(r["loi_g"], 10.03)
        for o, expected in {"SiO2": 3.71, "CaO": .74, "Al2O3": .41, "K2O": .26}.items():
            self.assertAlmostEqual(r["oxides"][o]["umf"], expected, delta=.02)

    def test_same_assay_reported_on_two_bases(self):
        m = self.book["materials"]["Whiting"].copy()
        self.book["materials"]["calcite-ignited"] = dict(m, basis="ignited", oxides_pct={"CaO": 100})
        self.book["recipes_g"].update({"dry": {"Whiting": 100}, "ignited": {"calcite-ignited": 100}})
        a, b = self.invoke("dry", "ignited")["results"]
        self.assertAlmostEqual(a["oxide_g"], 56.1)
        self.assertAlmostEqual(a["oxide_g"], b["oxide_g"])
        self.assertAlmostEqual(a["loi_g"], b["loi_g"])
        self.assertEqual(a["oxides"]["CaO"]["umf"], 1)

    def test_scale_and_common_denominator(self):
        self.book["recipes_g"]["scaled"] = {k: v * 7 for k, v in self.book["recipes_g"]["archive"].items()}
        report = self.invoke("archive", "scaled", "--flux", "Na2O,K2O")
        a, b = report["results"]
        self.assertAlmostEqual(b["flux_mol"], a["flux_mol"] * 7)
        for d in report["difference"].values():
            self.assertAlmostEqual(d["delta_umf"], 0)
        self.assertAlmostEqual(sum(a["oxides"][o]["umf"] for o in a["flux_oxides"]), 1)

    def test_published_lots_and_balance(self):
        report = self.invoke("archive", "replacement")
        self.assertAlmostEqual(report["difference"]["K2O"]["delta_g"], -.664)
        for r in report["results"]:
            self.assertAlmostEqual(r["batch_g"], r["oxide_g"] + r["loi_g"] + r["residual_g"])
            for o, amount in r["oxides"].items():
                for unit in ("umf", "g", "mol"):
                    total = sum(m["contributions"].get(o, {}).get(unit, 0) for m in r["materials"].values())
                    self.assertAlmostEqual(total, amount[unit])
        for row in report["difference"].values():
            self.assertAlmostEqual(sum(row["material_delta_umf"].values()), row["delta_umf"])
        self.assertNotEqual(report["difference"]["SiO2"]["material_delta_umf"]["Silica"], 0)

    def test_inclusive_assay_closure(self):
        self.book["recipes_g"]["edge"] = {"Edge": 100}
        for silica, accepted in ((64.07, True), (68.07, True),
                                 (64.069999999, False), (68.070000001, False)):
            with self.subTest(silica=silica):
                self.book["materials"]["Edge"] = {
                    "source": "decimal boundary", "basis": "dry", "loi_pct": 33.91,
                    "oxides_pct": {"CaO": 0.02, "SiO2": silica}}
                self.invoke("edge", error=None if accepted else "98–102%")

    def test_attribution_is_symmetric_and_neutral_to_batch_scale(self):
        self.book["recipes_g"]["double"] = {
            k: 2 * v for k, v in self.book["recipes_g"]["archive"].items()}
        scaled = self.invoke("archive", "double")["difference"]
        for row in scaled.values():
            self.assertAlmostEqual(row["oxide_composition_effect_umf"], 0)
            self.assertAlmostEqual(row["flux_normalization_effect_umf"], 0)
        ab = self.invoke("archive", "replacement")["difference"]
        ba = self.invoke("replacement", "archive")["difference"]
        for oxide, row in ab.items():
            composition = row["oxide_composition_effect_umf"]
            normalized = row["flux_normalization_effect_umf"]
            self.assertAlmostEqual(composition + normalized, row["delta_umf"])
            self.assertAlmostEqual(composition, -ba[oxide]["oxide_composition_effect_umf"])
            self.assertAlmostEqual(normalized, -ba[oxide]["flux_normalization_effect_umf"])
        self.assertGreater(ab["SiO2"]["oxide_composition_effect_umf"], 0)
        self.assertGreater(ab["SiO2"]["flux_normalization_effect_umf"], 0)

    def test_bad_denominator(self):
        self.invoke("archive", "--flux", "CuO", error="zero moles")
        self.invoke("archive", "--flux", "CuO,CuO", error="distinct")
        self.invoke("archive", "--flux", "NotOxide", error="supported")

    def test_bad_materials(self):
        self.book["materials"]["Silica"]["oxides_pct"]["typo"] = 1
        self.invoke("archive", error="unsupported oxide")
        self.book["materials"]["Silica"]["oxides_pct"] = {"SiO2": 42}
        self.invoke("archive", error="98–102%")
        self.book["materials"]["Silica"]["loi_pct"] = None
        self.invoke("archive", error="finite")

    def test_invalid_input(self):
        for qty in (-1, True, float("nan"), 0, 1e100):
            self.book["recipes_g"]["archive"]["Silica"] = qty
            self.invoke("archive", error="Silica")
        self.invoke("archive", error="duplicate JSON key", raw='{"x": 1, "x": 2}')
        self.invoke("archive", error="workbook", raw='[]')
        self.invoke("archive", error="Expecting", raw='{')
        self.invoke("missing", error="unknown recipe")
