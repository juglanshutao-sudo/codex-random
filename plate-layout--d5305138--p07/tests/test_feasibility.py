"""Known witnesses, independent physical constraints and explicit unknown budgets."""
import copy
from collections import Counter
from pathlib import Path
import unittest
from plate_layout.core import Problem, normalize_spec, solve, digest
from plate_layout.feasibility import initialize
from plate_layout.io import freeze, read_spec
from plate_layout.verify import verify_plan


def colored(rows,cols,counts):
    return {"name":"Structural fixture","plate":{"rows":rows,"columns":cols},
            "samples":[{"sample_id":g,"treatment":g,"biological_replicate":"b1","technical_replicates":n} for g,n in counts.items()],
            "constraints":{"no_adjacent_treatment":True}}


def independently_valid(spec,layout):
    """Direct unit reconstruction and physical grid checks; no core diagnostics."""
    rows,cols=spec["plate"]["rows"],spec["plate"]["columns"]
    units=[]
    for s in spec["samples"]:
        units += [(s["sample_id"],s["treatment"],s["biological_replicate"],rep) for rep in range(1,s["technical_replicates"]+1)]
    assert sorted(x for x in layout if x>=0)==list(range(len(units)))
    for r in range(rows):
        for c in range(cols):
            a=layout[r*cols+c]
            for rr,cc in [(r+1,c),(r,c+1)]:
                if rr>=rows or cc>=cols or a<0: continue
                b=layout[rr*cols+cc]
                if b<0: continue
                if spec["constraints"]["no_adjacent_treatment"]: assert units[a][1]!=units[b][1]
                if spec["constraints"]["no_adjacent_biological"]: assert units[a][1:3]!=units[b][1:3]
    for grouping in ["treatment","biological"]:
        for axis in ["row","column"]:
            cap=spec["constraints"][f"max_{grouping}_per_{axis}"]
            if cap is None: continue
            counts=Counter((units[u][1] if grouping=="treatment" else units[u][1:3],i//cols if axis=="row" else i%cols) for i,u in enumerate(layout) if u>=0)
            assert max(counts.values(),default=0)<=cap
    return True


class ConstructiveTests(unittest.TestCase):
    def run_init(self,raw,seed=0,nodes=20000,work=5000000):
        s=normalize_spec(raw); r=initialize(Problem(s),seed,nodes,work)
        if r["status"]=="feasible": self.assertTrue(independently_valid(s,r["layout"]))
        return r

    def test_full_96_and_384_need_no_soft_swaps(self):
        for nr,nc in [(8,12),(16,24)]:
            s=normalize_spec(colored(nr,nc,{"A":nr*nc//2,"B":nr*nc//2}))
            result=solve(s,seed=0,candidates=1,iterations=0,method="heuristic")
            self.assertEqual(result["candidates"][0]["initialization"]["method"],"bipartite_components")
            self.assertEqual(result["metrics"]["adjacent_treatment_pairs"],0)
            self.assertTrue(verify_plan(freeze(s,result))["valid"])

    def test_odd_geometry_unequal_counts_and_fixed_identity(self):
        raw=colored(5,5,{"A":13,"B":12}); raw["fixed_samples"]=[{"sample_id":"A","technical_replicate":7,"well":"A1"}]
        raw["constraints"].update(max_treatment_per_row=3,max_treatment_per_column=3)
        r=self.run_init(raw); self.assertEqual(r["status"],"feasible"); self.assertEqual(r["layout"][0],6)

    def test_nonadjacent_fixed_component_conflict_is_proved(self):
        raw=colored(2,4,{"A":4,"B":4}); raw["fixed_samples"]=[{"sample_id":"A","technical_replicate":1,"well":"A1"},{"sample_id":"A","technical_replicate":2,"well":"A4"}]
        r=self.run_init(raw); self.assertEqual(r["status"],"infeasible"); self.assertEqual(r["proof"]["kind"],"component_orientation_conflict")

    def test_disconnected_unequal_components_with_control_and_isolate(self):
        raw=colored(1,9,{"A":5,"B":2}); raw["reserved"]=["A8"]; raw["controls"]=[{"control_id":"blank","kind":"blank","wells":["A4"]}]
        raw["fixed_samples"]=[{"sample_id":"A","technical_replicate":1,"well":"A9"}]
        r=self.run_init(raw); self.assertEqual(r["status"],"feasible"); self.assertEqual(r["components"],3)
        self.assertEqual(r["layout"][3],-1); self.assertEqual(r["layout"][7],-1)
        raw["fixed_samples"]=[{"sample_id":"B","technical_replicate":1,"well":"A9"}]
        self.assertEqual(self.run_init(raw)["status"],"infeasible")

    def test_sparse_counted_empty_value_with_caps(self):
        raw=colored(2,4,{"A":3,"B":3}); raw["constraints"].update(max_treatment_per_row=2,max_treatment_per_column=1)
        r=self.run_init(raw); self.assertEqual(r["status"],"feasible"); self.assertEqual(r["method"],"counted_csp")
        self.assertEqual(r["layout"].count(-1),2)

    def test_three_colors_with_joint_row_and_column_caps(self):
        raw=colored(4,6,{"A":8,"B":8,"C":8}); raw["constraints"].update(max_treatment_per_row=2,max_treatment_per_column=2)
        self.assertEqual(self.run_init(raw)["status"],"feasible")

    def test_biological_only_latin_constraints(self):
        raw=colored(4,4,{"A":4,"B":4,"C":4,"D":4})
        for s in raw["samples"]: s["biological_replicate"]=s["sample_id"]; s["treatment"]="same"
        raw["constraints"]={"no_adjacent_biological":True,"max_biological_per_row":1,"max_biological_per_column":1}
        self.assertEqual(self.run_init(raw)["status"],"feasible")

    def test_node_and_work_limits_produce_unknown(self):
        raw=colored(4,6,{"A":8,"B":8,"C":8})
        self.assertEqual(self.run_init(raw,nodes=0)["status"],"unknown")
        self.assertEqual(self.run_init(raw,work=1)["status"],"unknown")
        self.assertEqual(self.run_init(raw)["status"],"feasible")

    def test_deterministic_initializer_replay(self):
        raw=colored(4,6,{"A":8,"B":8,"C":8})
        self.assertEqual(self.run_init(raw,seed=45),self.run_init(raw,seed=45))

    def test_supported_maximum_size_without_recursion_failure(self):
        self.assertEqual(self.run_init(colored(32,48,{"A":768,"B":768}))["status"],"feasible")

    def test_many_biological_groups_fit_default_initializer_budget(self):
        # Regression observed in the preserved 1.1.0 primary CLI run. This
        # checks a physical witness, not cache contents or implementation steps.
        raw=read_spec(Path(__file__).resolve().parents[1]/"examples/screen-384.json")
        self.assertEqual(self.run_init(raw,seed=0)["status"],"feasible")

    def test_resealed_initial_witness_corruption_is_rejected(self):
        s=normalize_spec(colored(4,6,{"A":8,"B":8,"C":8})); p=freeze(s,solve(s,candidates=1,iterations=10,method="heuristic"))
        p=copy.deepcopy(p); c=p["result"]["candidates"][0]; c["initial_layout"][0]=c["initial_layout"][1]
        p["plan_sha256"]=digest({k:v for k,v in p.items() if k!="plan_sha256"})
        self.assertFalse(verify_plan(p)["valid"])

    def test_resealed_work_accounting_and_missing_audit_are_rejected(self):
        s=normalize_spec(colored(4,6,{"A":8,"B":8,"C":8})); original=freeze(s,solve(s,candidates=1,iterations=0,method="heuristic"))
        for mutation in ("breakdown","model","audit","boolean_schema"):
            p=copy.deepcopy(original); init=p["result"]["candidates"][0]["initialization"]
            if mutation=="breakdown": init["work_breakdown"]["invented"]=1
            elif mutation=="model": del init["work_model"]
            elif mutation=="audit": del p["result"]["initialization_schema_version"]
            else: init["schema_version"]=True
            p["plan_sha256"]=digest({k:v for k,v in p.items() if k!="plan_sha256"})
            report=verify_plan(p)
            self.assertFalse(report["valid"],mutation)
            self.assertFalse(any("SHA" in e for e in report["errors"]),mutation)


if __name__=="__main__": unittest.main()
