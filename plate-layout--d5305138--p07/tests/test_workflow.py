"""Known-answer constraints, hostile mutations, persistence, and real CLI checks."""
import copy
import csv
import io
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from plate_layout.core import DesignError, Problem, SearchState, diagnose, digest, explain, normalize_spec, solve
from plate_layout.io import csv_text, freeze, read_json, read_spec, write_json
from plate_layout.verify import verify_plan
from plate_layout.cli import export_bundle


def spec(rows=2, columns=3):
    return {"name":"Test plate","plate":{"rows":rows,"columns":columns},
            "samples":[{"sample_id":"A","label":"repeated label","treatment":"a","biological_replicate":"1","technical_replicates":2},
                       {"sample_id":"B","label":"repeated label","treatment":"b","biological_replicate":"1","technical_replicates":2}]}


def seal(plan):
    plan["plan_sha256"]=digest({k:v for k,v in plan.items() if k!="plan_sha256"})
    return plan


class InputTests(unittest.TestCase):
    def test_duplicate_display_names_are_not_duplicate_ids(self):
        s=normalize_spec(spec()); self.assertTrue(verify_plan(freeze(s,solve(s)))["valid"])

    def test_duplicate_ids_fail(self):
        s=spec(); s["samples"][1]["sample_id"]="A"
        with self.assertRaisesRegex(DesignError,"Duplicate sample_id"): normalize_spec(s)

    def test_nonfinite_weight_and_boolean_replicates_fail(self):
        s=spec(); s["weights"]={"row":float("nan")}
        with self.assertRaises(DesignError): normalize_spec(s)
        s=spec(); s["samples"][0]["technical_replicates"]=True
        with self.assertRaises(DesignError): normalize_spec(s)

    def test_unknown_fields_fail(self):
        s=spec(); s["contraints"]={}
        with self.assertRaisesRegex(DesignError,"Unknown spec"): normalize_spec(s)

    def test_empty_identity_fails(self):
        s=spec(); s["samples"][0]["biological_replicate"]=" "
        with self.assertRaises(DesignError): normalize_spec(s)

    def test_noncanonical_wells_fail(self):
        for bad in ["A01","a1","C1","A0"]:
            with self.subTest(bad=bad):
                s=spec(); s["reserved"]=[bad]
                with self.assertRaises(DesignError): normalize_spec(s)

    def test_extended_row_names_round_trip(self):
        s=spec(32,1); s["samples"]=[]; s["controls"]=[{"control_id":"ref","kind":"reference","wells":["AF1"]}]
        s=normalize_spec(s); p=freeze(s,solve(s,candidates=1,iterations=0))
        self.assertTrue(verify_plan(p)["valid"])
        rows=list(csv.DictReader(io.StringIO(csv_text(p))))
        self.assertEqual(rows[-1]["well"],"AF1"); self.assertEqual(rows[-1]["status"],"control")

    def test_overcapacity_proof(self):
        s=spec(); s["reserved"]=["A1","A2","A3"]
        with self.assertRaises(DesignError) as caught: solve(normalize_spec(s))
        self.assertEqual(caught.exception.code,"proven_infeasible"); self.assertIn("Capacity proof",str(caught.exception))

    def test_controls_on_edges_but_never_reserved(self):
        s=spec(4,4); s["edge_exclusion"]=1; s["controls"]=[{"control_id":"blank","kind":"blank","wells":["A1"]}]
        n=normalize_spec(s); self.assertTrue(verify_plan(freeze(n,solve(n)))["valid"])
        s["reserved"]=["A1"]
        with self.assertRaisesRegex(DesignError,"overlaps"): normalize_spec(s)

    def test_json_duplicate_keys_and_nan_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"bad.json"
            for raw in ['{"name":"a","name":"b"}','{"value":NaN}']:
                p.write_text(raw)
                with self.assertRaises(DesignError): read_json(p)

    def test_csv_manifest_import_embeds_metadata(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); (root/"samples.csv").write_text("sample_id,label,treatment,biological_replicate,technical_replicates,source\nS1,重复名,处理,生物1,2,TUBE1\n",encoding="utf-8")
            write_json(root/"spec.json",{"plate":{"rows":2,"columns":3},"samples_csv":"samples.csv"})
            s=read_spec(root/"spec.json")
            self.assertEqual(s["samples"][0]["metadata"],{"source":"TUBE1"})
            self.assertEqual(s["samples"][0]["label"],"重复名"); self.assertNotIn("samples_csv",s)


class ConstraintTests(unittest.TestCase):
    def test_adjacency_independent_set_proof(self):
        s=spec(); s["samples"]=s["samples"][:1]; s["samples"][0]["technical_replicates"]=4
        s["constraints"]={"no_adjacent_treatment":True}; e=explain(normalize_spec(s))
        self.assertEqual(e["status"],"proven_infeasible"); self.assertIn("independent set",str(e["proofs"]))

    def test_fixed_position_conflict_proof(self):
        s=spec(); s["fixed_samples"]=[{"sample_id":"A","technical_replicate":1,"well":"A1"},{"sample_id":"A","technical_replicate":2,"well":"A2"}]
        s["constraints"]={"no_adjacent_treatment":True}
        self.assertIn("Fixed-position proof",str(explain(normalize_spec(s))["proofs"]))

    def test_cap_upper_bound_proof(self):
        s=spec(); s["samples"][0]["technical_replicates"]=3; s["constraints"]={"max_biological_per_row":1}
        self.assertIn("allows at most 2",str(explain(normalize_spec(s))["proofs"]))

    def test_biological_identity_spans_aliquots(self):
        s=spec(); s["samples"][1]["treatment"]="a"; s["constraints"]={"max_biological_per_row":1}
        e=explain(normalize_spec(s)); self.assertEqual(e["biological_units"],1); self.assertEqual(e["status"],"proven_infeasible")

    def test_asymmetric_capacity_targets_known_answer(self):
        s=spec(); s["reserved"]=["A1"]; s["weights"]={"adjacent_treatment":0,"adjacent_biological":0}
        m=diagnose(normalize_spec(s),[-1,0,2,1,3,-1])
        self.assertAlmostEqual(m["row_loss"],.04); self.assertEqual(m["row_targets"],[[.8,1.2],[.8,1.2]])

    def test_zero_budget_failure_not_called_infeasible(self):
        s=spec(4,4)
        for sample in s["samples"]: sample["technical_replicates"]=8
        s["constraints"]={"no_adjacent_treatment":True}
        with self.assertRaises(DesignError) as caught: solve(normalize_spec(s),seed=0,candidates=1,iterations=0,method="heuristic",initializer="random")
        self.assertEqual(caught.exception.code,"search_exhausted"); self.assertIn("not an infeasibility proof",str(caught.exception))

    def test_empty_and_fully_reserved_plate(self):
        s=spec(); s["samples"]=[]; s["reserved"]=["A1","A2","A3","B1","B2","B3"]
        s=normalize_spec(s); p=freeze(s,solve(s))
        self.assertEqual(p["result"]["metrics"]["objective"],0); self.assertIsNone(p["result"]["metrics"]["row_association"]["cramers_v"])
        self.assertTrue(verify_plan(p)["valid"])

    def test_incremental_swaps_match_fresh_recomputation(self):
        s=normalize_spec(spec(4,5)); state=SearchState(Problem(s),[0,1,2,3]+[-1]*16); rng=random.Random(912)
        for _ in range(100):
            i,j=rng.sample(range(20),2); state.swap(i,j)
            self.assertAlmostEqual(state.objective(),diagnose(s,state.layout)["objective"],places=9)

    def test_fixed_seed_entire_document_replay(self):
        s=normalize_spec(spec(4,5)); first=freeze(s,solve(s,seed=99,candidates=2,iterations=500)); second=freeze(s,solve(s,seed=99,candidates=2,iterations=500))
        self.assertEqual(first,second); self.assertTrue(verify_plan(first)["valid"])


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        s=normalize_spec(spec()); self.plan=freeze(s,solve(s))

    def test_saved_plan_and_both_csv_orders_reopen(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); write_json(root/"plan.json",self.plan); p=read_json(root/"plan.json")
            for order in ("row","column"):
                csv_path=root/f"{order}.csv"; csv_path.write_text(csv_text(p,order))
                self.assertTrue(verify_plan(p,csv_path)["valid"])

    def test_csv_coordinate_indices_match_known_order(self):
        rows=list(csv.DictReader(io.StringIO(csv_text(self.plan,"column"))))
        self.assertEqual([r["well"] for r in rows],["A1","B1","A2","B2","A3","B3"])
        self.assertEqual([int(r["row_major_index_0"]) for r in rows],[0,3,1,4,2,5])

    def test_hash_detects_unsealed_changes(self):
        p=copy.deepcopy(self.plan); p["spec"]["name"]="changed"
        report=verify_plan(p); self.assertFalse(report["valid"]); self.assertIn("SHA",str(report["errors"]))

    def test_semantic_verifier_catches_resealed_score(self):
        p=copy.deepcopy(self.plan); p["result"]["metrics"]["objective"]=-1; report=verify_plan(seal(p))
        self.assertFalse(report["valid"]); self.assertIn("objective",str(report["errors"]))

    def test_semantic_verifier_catches_resealed_duplicate_unit(self):
        p=copy.deepcopy(self.plan); occupied=[i for i,u in enumerate(p["result"]["layout"]) if u>=0]
        p["result"]["layout"][occupied[0]]=p["result"]["layout"][occupied[1]]
        report=verify_plan(seal(p)); self.assertFalse(report["valid"]); self.assertIn("duplicat",str(report["errors"]).lower())

    def test_candidate_corruption_detected_independently(self):
        p=copy.deepcopy(self.plan); p["result"]["candidates"][0]["metrics"]["row_association"]["chi_square"]=100
        self.assertFalse(verify_plan(seal(p))["valid"])

    def test_changed_csv_fails(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"bad.csv"; p.write_text(csv_text(self.plan).replace("repeated label","edited",1))
            self.assertFalse(verify_plan(self.plan,p)["valid"])

    def test_unknown_and_missing_csv_wells_fail(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"bad.csv"; p.write_text(csv_text(self.plan).replace(",A1,",",Z99,",1))
            self.assertFalse(verify_plan(self.plan,p)["valid"])

    def test_no_unrequested_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"plan.json"; write_json(p,self.plan)
            with self.assertRaises(DesignError): write_json(p,{})
            self.assertEqual(read_json(p),self.plan)

    def test_forced_export_removes_only_previous_generated_artifacts(self):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td); export_bundle(self.plan,out,("csv","svg")); (out/"notes.txt").write_text("keep")
            export_bundle(self.plan,out,("csv",),force=True)
            self.assertFalse((out/"plate.svg").exists()); self.assertEqual((out/"notes.txt").read_text(),"keep")
            self.assertEqual({f["name"] for f in read_json(out/"exports.json")["files"]},{"plan.json","validation.json","wells.csv","candidates.csv"})

    def test_unsafe_previous_bundle_manifest_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td); write_json(out/"exports.json",{"schema_version":1,"files":[{"name":"../outside.txt"}]})
            with self.assertRaisesRegex(DesignError,"unsafe"): export_bundle(self.plan,out,("csv",),force=True)

    def test_cli_round_trip_and_error_exit(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); write_json(root/"spec.json",spec()); out=root/"out"
            command=[sys.executable,"-m","plate_layout","plan",str(root/"spec.json"),"--out",str(out),"--formats","csv,svg"]
            result=subprocess.run(command,capture_output=True,text=True); self.assertEqual(result.returncode,0,result.stderr)
            result=subprocess.run([sys.executable,"-m","plate_layout","validate",str(out/"plan.json"),"--csv",str(out/"wells.csv")],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr); self.assertTrue(json.loads(result.stdout)["valid"])
            result=subprocess.run(command,capture_output=True,text=True); self.assertEqual(result.returncode,2); self.assertIn("output_exists",result.stderr)


if __name__=="__main__": unittest.main()
