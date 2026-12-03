"""Run both public entry points on analytically known contacts and decimal exposures."""
import copy
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path.cwd()
original = json.loads((root / "examples/mirror.json").read_text())
with tempfile.TemporaryDirectory() as work:
    folder = Path(work)
    env = {**os.environ, "MPLCONFIGDIR": str(folder / "mpl"), "XDG_CACHE_HOME": str(folder / "cache")}
    def check(label, r, required_count):
        inputs, group, out, prof = (folder / k for k in ("event.json", "groups.json", "fixed", "profile"))
        inputs.write_text(json.dumps(r))
        group.write_text(json.dumps({"groups": [{"clock": "field", "records": [r["stations"][0]["id"]], "delta_s": [0, 0]}]}))
        for command in ([sys.executable,"-B","chords.py",inputs,out], [sys.executable,"-B","clock_profile.py",inputs,group,prof]):
            subprocess.run(command, cwd=root, env=env, capture_output=True, check=True)
        baseline = json.loads((out / "report.json").read_text())["allowed"]
        p = json.loads((prof / "clock-summary.json").read_text())
        actual = (baseline, p["original_allowed"], p["possible"], p["all_offsets"])
        print(label, "expected", required_count, "actual", actual, "PASS" if actual == (required_count,)*4 else "FAIL")
    def event(kind):
        r = copy.deepcopy(original)
        r["grid"] = {"f": [0], "g": [3], "a": [5], "b": [5], "angle_deg": [0]}
        r["stations"] = [r["stations"][1]]
        r["stations"][0].update(kind=kind, clock_add_s=0)
        return r
    for frame,q,label in [([2.5,3],.5,"345"),([.2,.3],.1,"decimal")]:
        for threshold,required,name in [(math.nextafter(q,0),0,"below"),(q,0,"equal"),(math.nextafter(q,math.inf),1,"above")]:
            r=event("negative")
            if label == "decimal":
                r["stations"][0]["fg_km"] = [0,0]
                r["grid"].update(g=[0],a=[2],b=[1])
            r["stations"][0].update(live_s=[frame],detect_s=threshold)
            check(label+" threshold "+name,r,required)
    for ingress,required,name in [("2025-12-31T23:59:57Z",1,"exact"),("2025-12-31T23:59:57.000001Z",0,"late")]:
        r=event("positive")
        r["stations"][0].update(contacts_utc=[ingress,"2026-01-01T00:00:03Z"],tolerance_s=[0,0])
        check("345 positive "+name,r,required)
