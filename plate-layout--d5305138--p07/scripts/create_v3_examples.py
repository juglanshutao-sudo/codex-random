"""Deterministic V3 inputs, independent parity/Latin witnesses, no solver calls."""
from collections import Counter
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]; TARGET=ROOT/"examples/v3"; TARGET.mkdir(exist_ok=True)


def board(rows,cols,counts,name):
    return {"schema_version":1,"name":name,"plate":{"rows":rows,"columns":cols,"plate_id":name.upper().replace(" ","-")[:30]},
            "samples":[{"sample_id":g,"treatment":g,"biological_replicate":"1","technical_replicates":n} for g,n in counts.items()],
            "constraints":{"no_adjacent_treatment":True},"notes":"Synthetic feasibility stress fixture; not an actual assay."}


def save(name,spec):
    path=TARGET/(name+".json"); text=json.dumps(spec,ensure_ascii=False,indent=2)+"\n"
    if path.exists() and path.read_text()!=text: raise RuntimeError(f"Refusing to change frozen input {path}; use a new fixture name.")
    path.write_text(text)


for rows,cols in [(8,12),(16,24)]:
    save(f"strict-{rows*cols}",board(rows,cols,{"A":rows*cols//2,"B":rows*cols//2},f"Strict two-color {rows*cols}"))
odd=board(5,5,{"A":13,"B":12},"Unequal counts with fixed unit")
odd["fixed_samples"]=[{"sample_id":"A","technical_replicate":7,"well":"A1"}]
odd["constraints"].update(max_treatment_per_row=3,max_treatment_per_column=3); save("odd-25",odd)
bad=board(5,5,{"A":12,"B":13},"Incompatible component counts")
bad["fixed_samples"]=[{"sample_id":"A","technical_replicate":1,"well":"A1"}]; save("infeasible-counts-25",bad)
bad=board(2,5,{"A":5,"B":5},"Conflicting distant fixed wells")
bad["fixed_samples"]=[{"sample_id":"A","technical_replicate":1,"well":"A1"},{"sample_id":"A","technical_replicate":2,"well":"A4"}]; save("infeasible-parity-10",bad)
disconnected=board(1,9,{"A":5,"B":2},"Disconnected components and isolate")
disconnected["reserved"]=["A8"]; disconnected["controls"]=[{"control_id":"Q","kind":"blank","wells":["A4"]}]
disconnected["fixed_samples"]=[{"sample_id":"A","technical_replicate":1,"well":"A9"},{"sample_id":"A","technical_replicate":2,"well":"A1"}]; save("disconnected-9",disconnected)
reserved=["D6","E7","F4"]; controls=["A1","H12","C3"]
eligible=[(r,c) for r in range(1,7) for c in range(1,11) if chr(65+r)+str(c+1) not in reserved+controls]
counts=Counter("A" if (r+c)%2==0 else "B" for r,c in eligible)
holes=board(8,12,{g:counts[g] for g in ["A","B"]},"Edges controls holes and fixed unit")
holes.update(edge_exclusion=1,reserved=reserved,controls=[{"control_id":"BLANK","label":"Buffer blank","kind":"blank","wells":controls}],fixed_samples=[{"sample_id":"A","technical_replicate":1,"well":"B2"}])
holes["constraints"].update(max_treatment_per_row=5,max_treatment_per_column=3); save("holes-96",holes)
multi=board(4,6,{"A":8,"B":8,"C":8},"Three colors with both axis caps")
multi["constraints"].update(max_treatment_per_row=2,max_treatment_per_column=2); save("multicolor-24",multi)
bio=board(4,4,{g:4 for g in ["A","B","C","D"]},"Biological groups across rows and columns")
for s in bio["samples"]: s["biological_replicate"]=s["sample_id"]; s["treatment"]="Shared treatment"
bio["constraints"]={"no_adjacent_biological":True,"max_biological_per_row":1,"max_biological_per_column":1}
bio["fixed_samples"]=[{"sample_id":"A","technical_replicate":3,"well":"B2"}]; save("biological-16",bio)
mixed=board(4,6,{},"Mixed biological and treatment caps")
mixed["samples"]=[{"sample_id":f"{t}-{b}","treatment":t,"biological_replicate":str(b),"technical_replicates":2} for t in ["A","B","C"] for b in [1,2]]
mixed["constraints"].update(no_adjacent_biological=True,max_biological_per_row=1,max_biological_per_column=1,max_treatment_per_row=2,max_treatment_per_column=1)
mixed.update(controls=[{"control_id":"BLANK","kind":"blank","wells":["A1","D6"]}],reserved=["B3"],fixed_samples=[{"sample_id":"A-1","technical_replicate":1,"well":"B2"}]); save("mixed-24",mixed)
for rows,cols in [(8,12),(16,24)]:
    four=board(rows,cols,{g:rows*cols//4 for g in ["A","B","C","D"]},f"Four colors exact axis caps {rows*cols}")
    four["constraints"].update(max_treatment_per_row=cols//4,max_treatment_per_column=rows//4); save(f"four-color-{rows*cols}",four)
print("Wrote 12 stable V3 specs; holes-96 treatment counts:",dict(counts))
