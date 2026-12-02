"""Independent finite physical-layout oracle; never imports solver diagnostics."""
from collections import Counter
import argparse
import itertools
import json
from pathlib import Path
import random
import sys
import time

ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from plate_layout.core import Problem, normalize_spec
from plate_layout.feasibility import initialize


class Oracle:
    def __init__(self,raw):
        self.raw=raw
        if raw["plate"].get("format") in (96,384):
            self.rows,self.cols={96:(8,12),384:(16,24)}[raw["plate"]["format"]]
        else: self.rows,self.cols=raw["plate"]["rows"],raw["plate"]["columns"]
        def row_name(index):
            value=index+1; name=""
            while value:
                value,remainder=divmod(value-1,26); name=chr(65+remainder)+name
            return name
        self.size=self.rows*self.cols; self.names=[row_name(r)+str(c+1) for r in range(self.rows) for c in range(self.cols)]
        blocked=set(raw.get("reserved",[]))|{w for control in raw.get("controls",[]) for w in control["wells"]}
        edge=raw.get("edge_exclusion",0)
        self.available=[r*self.cols+c for r in range(self.rows) for c in range(self.cols) if self.names[r*self.cols+c] not in blocked and min(r,c,self.rows-1-r,self.cols-1-c)>=edge]
        self.units=[]
        for s in raw["samples"]:
            for rep in range(1,s["technical_replicates"]+1): self.units.append((s["sample_id"],s["treatment"],s["biological_replicate"],rep))
        by_id={(u[0],u[3]):i for i,u in enumerate(self.units)}
        self.fixed={self.names.index(f["well"]):by_id[(f["sample_id"],f["technical_replicate"])] for f in raw.get("fixed_samples",[])}
        self.edges=[(r*self.cols+c,r*self.cols+c+1) for r in range(self.rows) for c in range(self.cols-1)]
        self.edges += [(r*self.cols+c,(r+1)*self.cols+c) for r in range(self.rows-1) for c in range(self.cols)]

    def valid(self,layout):
        if len(layout)!=self.size or sorted(u for u in layout if u>=0)!=list(range(len(self.units))): return False
        if any(u>=0 and i not in self.available for i,u in enumerate(layout)): return False
        if any(layout[i]!=u for i,u in self.fixed.items()): return False
        constraints=self.raw.get("constraints",{})
        for a,b in self.edges:
            if layout[a]<0 or layout[b]<0: continue
            x,y=self.units[layout[a]],self.units[layout[b]]
            if constraints.get("no_adjacent_treatment",False) and x[1]==y[1]: return False
            if constraints.get("no_adjacent_biological",False) and x[1:3]==y[1:3]: return False
        for grouping in ("treatment","biological"):
            for axis in ("row","column"):
                cap=constraints.get(f"max_{grouping}_per_{axis}")
                if cap is None: continue
                counts=Counter()
                for i,u in enumerate(layout):
                    if u>=0:
                        group=self.units[u][1] if grouping=="treatment" else self.units[u][1:3]
                        counts[(group,i//self.cols if axis=="row" else i%self.cols)]+=1
                if any(n>cap for n in counts.values()): return False
        return True

    def enumerate(self):
        count=feasible=0; witness=None
        for placement in itertools.permutations(self.available,len(self.units)):
            layout=[-1]*self.size
            for unit,pos in enumerate(placement): layout[pos]=unit
            count+=1
            if self.valid(layout):
                feasible+=1
                if witness is None: witness=layout
        return count,feasible,witness


def cases():
    rng=random.Random(730621); result=[]
    for index in range(180):
        rows,cols=[(2,3),(1,6),(3,2),(2,4)][index%4]
        all_positions=list(range(rows*cols)); rng.shuffle(all_positions)
        removed=max(0,rows*cols-6)+rng.randrange(0,3)
        unavailable=all_positions[:removed]; available=all_positions[removed:]
        names=lambda pos:chr(65+pos//cols)+str(pos%cols+1)
        total=rng.randrange(len(available)+1); sample_count=rng.randrange(1,min(total,4)+1) if total else 0
        counts=[1]*sample_count
        for _ in range(total-sample_count): counts[rng.randrange(sample_count)]+=1
        samples=[{"sample_id":f"s{i}","label":"same display label","treatment":f"T{rng.randrange(3)}","biological_replicate":f"B{rng.randrange(2)}","technical_replicates":n} for i,n in enumerate(counts)]
        control=unavailable[-1:] if unavailable and index%3==0 else []
        reserved=unavailable[:-1] if control else unavailable
        raw={"name":f"Oracle {index:03d}","plate":{"rows":rows,"columns":cols},"samples":samples,"reserved":[names(i) for i in reserved],
             "controls":[{"control_id":"Q","kind":"reference","wells":[names(control[0])]}] if control else [],
             "constraints":{"no_adjacent_treatment":bool(rng.randrange(2)),"no_adjacent_biological":bool(rng.randrange(2))}}
        for grouping in ("treatment","biological"):
            for axis in ("row","column"):
                if rng.random()<.55: raw["constraints"][f"max_{grouping}_per_{axis}"]=rng.randrange(1,4)
        identities=[(s["sample_id"],rep) for s in samples for rep in range(1,s["technical_replicates"]+1)]
        rng.shuffle(identities); rng.shuffle(available)
        raw["fixed_samples"]=[{"sample_id":sid,"technical_replicate":rep,"well":names(pos)} for (sid,rep),pos in zip(identities[:rng.randrange(min(2,total)+1)],available)]
        result.append(raw)
    return result


def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--out",default="evidence/v3/oracle-primary.json"); args=parser.parse_args()
    target=ROOT/args.out
    if target.exists(): raise SystemExit("Choose a fresh --out filename; prior oracle results are preserved.")
    inputs=cases(); input_path=ROOT/"evidence/v3/oracle-inputs.json"
    encoded=json.dumps(inputs,ensure_ascii=False,indent=2)+"\n"
    if input_path.exists() and input_path.read_text()!=encoded: raise RuntimeError("Frozen oracle inputs changed")
    input_path.parent.mkdir(parents=True,exist_ok=True); input_path.write_text(encoded)
    records=[]; failures=[]; start=time.perf_counter()
    for index,raw in enumerate(inputs):
        oracle=Oracle(raw); count,feasible,witness=oracle.enumerate(); expected="feasible" if feasible else "infeasible"
        record={"case":index,"assignments_enumerated":count,"feasible_assignments":feasible,"oracle_status":expected,"oracle_witness":witness,"strategies":[]}
        for strategy in ("auto","csp"):
            result=initialize(Problem(normalize_spec(raw)),index,20000,5000000,strategy)
            valid=result["status"]!="feasible" or oracle.valid(result["layout"])
            match=result["status"]==expected and valid
            record["strategies"].append({"strategy":strategy,"matches_oracle":match,"witness_independently_valid":valid,**{k:v for k,v in result.items() if k!="layout"}})
            if not match: failures.append({"case":index,"strategy":strategy,"expected":expected,"actual":result["status"],"valid":valid})
        records.append(record)
    data={"protocol":"docs/v3-validation-protocol.md","input_file":str(input_path.relative_to(ROOT)),"generation_seed":730621,"instances":len(records),"assignments_enumerated":sum(r["assignments_enumerated"] for r in records),
          "feasible_instances":sum(r["oracle_status"]=="feasible" for r in records),"infeasible_instances":sum(r["oracle_status"]=="infeasible" for r in records),"strategies_per_case":["auto","csp"],"failures":failures,"elapsed_seconds":time.perf_counter()-start,"records":records}
    target.parent.mkdir(parents=True,exist_ok=True); target.write_text(json.dumps(data,indent=2)+"\n")
    print(json.dumps({k:v for k,v in data.items() if k!="records"},indent=2))
    return bool(failures)


if __name__=="__main__": raise SystemExit(main())
