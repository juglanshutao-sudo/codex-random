"""Regenerate deterministic, explicitly synthetic example input files."""
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
EXAMPLES=ROOT/"examples"
EXAMPLES.mkdir(exist_ok=True)


def save(name,value):
    (EXAMPLES/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


with (EXAMPLES/"kinase-samples.csv").open("w",encoding="utf-8",newline="") as f:
    writer=csv.writer(f); writer.writerow(["sample_id","label","treatment","biological_replicate","technical_replicates","source_tube"])
    for prefix,treatment in [("VEH","Vehicle"),("LOW","Low dose"),("MID","Mid dose"),("HIGH","High dose")]:
        for b in range(1,7):
            writer.writerow([f"{prefix}-{b:02d}",f"Specimen {b:02d}",treatment,f"BIO-{b:02d}",2,f"TUBE-{prefix}-{b:02d}"])
save("kinase-96.json",{
    "schema_version":1,"name":"Kinase panel / paired technical wells","plate":{"format":96,"plate_id":"KIN-096-A"},
    "samples_csv":"kinase-samples.csv","edge_exclusion":1,"reserved":["D6","E7"],
    "controls":[{"control_id":"BLANK","label":"Buffer blank","kind":"blank","wells":["A1","H12"]},
                {"control_id":"REF","label":"Pooled reference","kind":"reference","wells":["A12","H1"]}],
    "fixed_samples":[{"sample_id":"VEH-01","technical_replicate":1,"well":"B2"}],
    "constraints":{"no_adjacent_biological":True,"max_biological_per_row":1,"max_biological_per_column":1},
    "weights":{"row":1,"column":1,"adjacent_treatment":.6,"adjacent_biological":1},
    "notes":"Synthetic workflow fixture: four treatments × six biological replicates × two technical wells. Display labels intentionally repeat across treatments. No biological measurements or patient data."})
save("screen-384.json",{
    "schema_version":1,"name":"Screening plate / six treatment arms","plate":{"format":384,"plate_id":"SCR-384-B"},
    "samples":[{"sample_id":f"{t}-{b:02d}","treatment":t,"biological_replicate":f"BIO-{b:02d}","technical_replicates":2}
               for t in ["Vehicle","Dose 1","Dose 2","Dose 3","Dose 4","Reference drug"] for b in range(1,25)],
    "edge_exclusion":1,"reserved":["H12","H13","I12","I13"],
    "controls":[{"control_id":"BLANK","kind":"blank","wells":["A1","P24"]},{"control_id":"POS","kind":"positive","wells":["A24","P1"]}],
    "constraints":{"no_adjacent_biological":True,"max_biological_per_row":1,"max_biological_per_column":1},
    "notes":"Synthetic 288-unit screening layout, not an actual assay. Each treatment has 24 biological identities and two technical wells per identity."})
save("custom-24.json",{
    "schema_version":1,"name":"Asymmetric custom plate","plate":{"rows":4,"columns":6,"plate_id":"CUS-024-C"},
    "samples":[{"sample_id":f"{t}{b}","treatment":t,"biological_replicate":str(b),"technical_replicates":2} for t in ["Alpha","Beta","Gamma"] for b in [1,2]],
    "reserved":["A1","A2","A3","B6"],"controls":[{"control_id":"BLK","kind":"blank","wells":["D1","D6"]}],
    "fixed_samples":[{"sample_id":"Alpha1","technical_replicate":1,"well":"B2"}],
    "constraints":{"no_adjacent_treatment":True,"max_biological_per_row":1},
    "notes":"Synthetic asymmetric-capacity example. Treatment targets follow eligible capacity, not a naive equal target for every row."})
save("empty-6.json",{"schema_version":1,"name":"Reserved preparation plate","plate":{"rows":2,"columns":3},"samples":[],"reserved":["A1"],"controls":[{"control_id":"BLANK","kind":"blank","wells":["B3"]}],"notes":"Empty sample manifest is valid; degenerate association is undefined."})
save("unicode-6.json",{
    "schema_version":1,"name":"孔板排布复核","plate":{"rows":2,"columns":3,"plate_id":"中文板-01"},
    "samples":[{"sample_id":"样本甲","label":"共享显示名称","treatment":"载体","biological_replicate":"生物一","technical_replicates":2},
               {"sample_id":"样本乙","label":"共享显示名称","treatment":"处理","biological_replicate":"生物一","technical_replicates":2}],
    "reserved":["A3"],"controls":[{"control_id":"空白","label":"缓冲液空白","kind":"blank","wells":["B3"]}],
    "constraints":{"no_adjacent_treatment":True},"notes":"中文合成示例；重复显示名不合并独立样本。"})
save("infeasible-adjacency.json",{
    "schema_version":1,"name":"Known impossible adjacency","plate":{"rows":2,"columns":3},
    "samples":[{"sample_id":"A","treatment":"A","biological_replicate":"1","technical_replicates":4}],
    "constraints":{"no_adjacent_treatment":True}})
print("Wrote six specifications and one CSV manifest under examples/.")
