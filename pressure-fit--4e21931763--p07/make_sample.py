import csv
import json
from pathlib import Path
base = Path(__file__).parent
with (base / "data/dtu-annex-f.csv").open() as f:
    rows = list(csv.DictReader(f))
readings = [{"pressure": float(r["building_pa"]), "flow": float(r["envelope_flow_ls"])} for r in rows]
meta = json.loads((base / "data/dtu-meta.json").read_text())
with (base / "data/dtu-readings.csv").open("w") as f:
    f.write("pressure_pa,flow\n")
    for r in readings:
        f.write(f"{r['pressure']},{r['flow']}\n")
workspace = {"format":"pressure-fit/1","referencePa":50,"runs":[dict(meta, readings=readings)]}
(base / "sample.js").write_text("globalThis.sampleWorkspace = " + json.dumps(workspace, ensure_ascii=False, indent=2) + ";\n")
runs = []
for stage, label, c, unit in [("before","改造前",23,"L/s"),("after","改造后",18,"m3/h")]:
    run = dict(meta, name="模拟住宅 · "+label, building="模拟住宅 A", source="解析幂律合成数据，非现场试验", preparation="同一密封边界", stage=stage,
               pressureMode="corrected", baselinePrePa=None, baselinePostPa=None, flowUnit=unit, volumeM3=300,
               readings=[{"pressure":-p,"flow": round(c*p**0.65*(3.6 if unit=="m3/h" else 1),8)} for p in (12,20,30,40,50,60)])
    runs.append(run)
(base / "data/retrofit-demo.json").write_text(json.dumps(dict(workspace,runs=runs),ensure_ascii=False,indent=2)+"\n")
