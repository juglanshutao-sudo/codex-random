import copy
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from wrench_fixture.model import Design, DesignError
from wrench_fixture.solver import solve, ray_capacity, force_closure, robust_box, force_domain
from wrench_fixture.verify import verify_allocation, verify_witness
from test_core import opposed

ROOT = Path(__file__).resolve().parents[1]


class IndependentPhysicalChecks(unittest.TestCase):
    def test_corrupted_force_rejected(self):
        rows = [{"id":"left","force_n":[20,10],"edge_coefficients_n":[0,20]},
                {"id":"right","force_n":[-20,10],"edge_coefficients_n":[20,0]}]
        self.assertTrue(verify_allocation(opposed(), [0,-20,0], rows)["passed"])
        rows[0]["force_n"][1] += 1
        self.assertFalse(verify_allocation(opposed(), [0,-20,0], rows)["passed"])
        self.assertFalse(verify_allocation(opposed(), [0,-20,0], None)["passed"])

    def test_balanced_but_friction_violating(self):
        rows = [{"id":"left","force_n":[1,10]},{"id":"right","force_n":[-1,10]}]
        check = verify_allocation(opposed(), [0,-20,0], rows)
        self.assertEqual(check["residual"], [0,0,0])
        self.assertFalse(check["passed"])

    def test_forged_witness_rejected(self):
        design, wrench = opposed(), [0,-30,.8]
        witness = solve(design, wrench)["witness"]
        self.assertTrue(verify_witness(design, wrench, witness)["passed"])
        forged = copy.deepcopy(witness)
        forged["covector"] = [-v for v in witness["covector"]]
        self.assertFalse(verify_witness(design, wrench, forged)["passed"])
        forged.update(covector=[0,0,0], verified=True)
        self.assertFalse(verify_witness(design, wrench, forged)["passed"])
        self.assertFalse(verify_witness(design, wrench, None)["passed"])

    def test_failure_witness_cannot_disprove_feasible_load(self):
        witness = solve(opposed(), [0,-30,.8])["witness"]
        self.assertFalse(verify_witness(opposed(), [0,-20,0], witness)["passed"])

    def test_single_contact_diagnostics(self):
        design = Design.load(ROOT / "examples/single_contact.json")
        self.assertFalse(force_closure(design)["force_closure"])
        self.assertEqual(solve(design, [-20,-40,0])["status"], "feasible")
        self.assertEqual(solve(design, [-30,-40,0])["limitation"], "friction_cone_limited")
        self.assertEqual(solve(design, [0,0,1])["limitation"], "geometry_or_unilateral_normal_limited")

    def test_all_contacts_disabled_and_zero_load(self):
        design = opposed().edited(disable=["left","right"])
        self.assertEqual(solve(design, [0,0,0])["status"], "feasible")
        bad = solve(design, [0,-1,0])
        self.assertEqual(bad["status"], "infeasible_certified")
        self.assertTrue(bad["witness"]["verified"])
        self.assertEqual(ray_capacity(design, [0,-1,0])["factor"], 0)
        self.assertEqual(ray_capacity(design, [0,0,0])["status"], "unbounded")

    def test_origin_change_preserves_physics(self):
        data = opposed().to_dict()
        data["reference_origin"] = [.1,.2]
        # tau_new = tau_old - displacement cross external_force = 0 - (.1 * -20) = +2.
        result = solve(Design.from_dict(data), [0,-20,2])
        self.assertEqual(result["status"], "feasible")
        self.assertAlmostEqual(result["total_normal_n"], 40, places=7)
        self.assertTrue(result["verification"]["passed"])

    def test_rotation_preserves_normal_optimum(self):
        data, angle = opposed().to_dict(), .713
        def rotate(p):
            return [math.cos(angle)*p[0]-math.sin(angle)*p[1], math.sin(angle)*p[0]+math.cos(angle)*p[1]]
        for c in data["contacts"]:
            c["position"], c["normal"] = rotate(c["position"]), rotate(c["normal"])
        result = solve(Design.from_dict(data), [*rotate([0,-20]),0])
        self.assertEqual(result["status"], "feasible")
        self.assertAlmostEqual(result["total_normal_n"], 40, places=6)

    def test_box_beyond_analytic_margin_fails(self):
        result = robust_box(opposed(), [0,-20,0], [0,12,.6])
        self.assertFalse(result["requested_box_feasible"])
        self.assertAlmostEqual(result["scale_margin"], 5/6, places=7)
        self.assertTrue(any(v["result"]["status"] == "infeasible_certified" for v in result["vertices"]))

    def test_empty_and_degenerate_slice(self):
        design = Design.load(ROOT / "examples/single_contact.json")
        self.assertEqual(force_domain(design,1,8)["status"], "empty")
        result = force_domain(design.edited(mu={"floor":0}),0,8)
        self.assertEqual(result["dimension"], 1)
        self.assertEqual(result["area_n2"], 0)
        self.assertEqual(result["vertices"], [[0,-100],[0,0]])

    def test_near_outside_slice_is_unknown_not_feasible(self):
        design = opposed().edited(disable=["left","right"])
        self.assertEqual(force_domain(design,1e-11,8)["status"], "numerical_uncertainty")
        self.assertEqual(force_domain(design,1,8)["status"], "empty")

    def test_unverified_box_vertices_remain_unknown(self):
        # Deliberately simulate solver uncertainty to test the public truth-state contract,
        # not physical output or a successful numerical experiment.
        unknown = {"status":"numerical_uncertainty","contacts":[],"total_normal_n":None}
        with patch("wrench_fixture.solver.solve", return_value=unknown):
            result = robust_box(opposed(), [0,-20,0], [0,2,.1])
        self.assertIsNone(result["requested_box_feasible"])
        self.assertEqual(result["requested_box_status"], "unverified")


class PersistenceAndInput(unittest.TestCase):
    def test_mm_and_nmm_match_si(self):
        data = opposed().to_dict()
        data["units"] = {"position":"mm","force":"N","moment":"N*mm"}
        for c in data["contacts"]:
            c["position"] = [v*1000 for v in c["position"]]
        for c in data["load_cases"]:
            c["wrench"][2] *= 1000
            c["tolerance"][2] *= 1000
        alternate = Design.from_dict(data)
        self.assertEqual(alternate.to_dict(), opposed().to_dict())
        self.assertEqual(alternate.digest, opposed().digest)

    def test_save_reopen_preserves_edits_and_unicode(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"saved.json"
            design = opposed().edited(disable=["right"], mu={"left":.3}, name="中文夹持试验")
            design.save(path)
            restored = Design.load(path)
            self.assertEqual(design.digest, restored.digest)
            self.assertFalse(restored.contacts[1].enabled)
            self.assertEqual(restored.contacts[0].mu, .3)

    def test_oblique_normal_digest_survives_repeated_reopen(self):
        data = opposed().to_dict()
        data["contacts"][0]["normal"], data["contacts"][1]["normal"] = [1,1], [-1,-1]
        design = Design.from_dict(data)
        digest = design.digest
        with tempfile.TemporaryDirectory() as tmp:
            for _ in range(5):
                design.save(Path(tmp)/"oblique.json")
                design = Design.load(Path(tmp)/"oblique.json")
                self.assertEqual(design.digest, digest)

    def test_invalid_numeric_and_schema_fields_rejected(self):
        changes = [lambda d:d["contacts"][0].update(mu=float("nan")), lambda d:d["contacts"][0].update(normal=[0,0]),
                   lambda d:d["contacts"][0].update(normal_cap=True), lambda d:d["contacts"][0].update(normal_cap=-1),
                   lambda d:d["contacts"][0].update(enable=False), lambda d:d.update(name="a\nb"), lambda d:d.update(schema_version=1.0)]
        for change in changes:
            data = opposed().to_dict()
            change(data)
            with self.subTest(data=data), self.assertRaises(DesignError):
                Design.from_dict(data)

    def test_duplicate_and_nonfinite_json_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"bad.json"
            path.write_text('{"name":"a","name":"b"}')
            with self.assertRaisesRegex(DesignError,"duplicate JSON key"):
                Design.load(path)
            path.write_text('{"name":NaN}')
            with self.assertRaisesRegex(DesignError,"not finite"):
                Design.load(path)

    def test_unknown_contact_edit_rejected(self):
        with self.assertRaisesRegex(DesignError,"unknown contact"):
            opposed().edited(disable=["typo"])


class CLIWorkflow(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run([sys.executable,"-m","wrench_fixture",*map(str,args)],cwd=ROOT,capture_output=True,text=True,timeout=30)

    def test_real_init_edit_reopen_compare(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            design = tmp/"design.json"
            self.assertEqual(self.cli("init",design).returncode,0)
            first = self.cli("analyze",design,"--out",tmp/"first","--samples",8,"--no-render")
            self.assertEqual(first.returncode,0,first.stderr)
            self.assertTrue((tmp/"first/contacts.csv").exists())
            second = self.cli("analyze",tmp/"first/design.resolved.json","--out",tmp/"second","--samples",8,"--no-render")
            self.assertEqual(second.returncode,0,second.stderr)
            self.assertEqual(json.loads((tmp/"first/report.json").read_text()),json.loads((tmp/"second/report.json").read_text()))
            variant = tmp/"variant.json"
            edit = self.cli("edit",design,"--out",variant,"--mu","left=0.3","--name","Reduced friction")
            self.assertEqual(edit.returncode,0,edit.stderr)
            comparison = self.cli("compare",design,variant,"--out",tmp/"comparison","--no-render")
            self.assertEqual(comparison.returncode,0,comparison.stderr)
            self.assertTrue(json.loads((tmp/"comparison/comparison.json").read_text())["same_scenarios_verified"])

    def test_invalid_input_and_feasibility_exit_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = self.cli("analyze","examples/opposed_jaws.json","--out",tmp,"--disable","typo","--no-render")
            self.assertEqual(bad.returncode,2)
            self.assertIn("unknown contact",bad.stderr)
            self.assertNotIn("Traceback",bad.stderr)
            fail = self.cli("analyze","examples/opposed_jaws.json","--out",tmp,"--samples",8,"--require-feasible","--no-render")
            self.assertEqual(fail.returncode,4)

    def test_comparison_rejects_unequal_scenarios(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.cli("compare","examples/opposed_jaws.json","examples/single_contact.json","--out",tmp,"--no-render")
            self.assertEqual(result.returncode,2)
            self.assertIn("identical case IDs",result.stderr)


if __name__ == "__main__":
    unittest.main()
