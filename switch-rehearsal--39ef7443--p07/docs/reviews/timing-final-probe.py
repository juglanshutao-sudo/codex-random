"""Check timing summaries against full normal-entry replays for two old/new traces."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
app = Path(sys.argv[1]).resolve()
ex = app / "examples"
def evaluate(log, *args):
    out = subprocess.check_output([sys.executable, str(app/"replay.py"), str(ex/"pause.obf"), str(log), str(ex/"600.json"), str(ex/"850.json"), "--json", *args])
    return json.loads(out)
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder)/"raw.json"
    for base, radius in [([600,620,1200],25),([598,648,1198],53)]:
        trial = dict(id="r",end_ms=1800,presses_ms=base)
        all_trials = [trial]
        offsets = {}
        for axis,t in enumerate(base):
            offsets[axis] = {}
            for dt in range(-radius,radius+1):
                values=base.copy()
                values[axis]+=dt
                if not dt or sorted(values)!=values or values[0]<0 or values[-1]>1800: continue
                key=f"r{axis}_{dt}"
                offsets[axis][dt]=key
                all_trials.append(dict(trial,id=key,presses_ms=values))
        doc=dict(board_id="pause-board",source="reviewer synthetic edges",trials=all_trials)
        path.write_text(json.dumps(doc))
        direct=evaluate(path)["simulated_runs"]
        doc["trials"]=[trial]
        path.write_text(json.dumps(doc))
        reported=evaluate(path,"--timing","r",str(radius))["timing_sensitivity"]["runs"]
        for group,summary in zip(direct,reported,strict=True):
            selected={r["id"]:r["selection"] for r in group["trials"]}
            for axis,p in enumerate(summary["presses"]):
                differs={dt:k for dt,k in offsets[axis].items() if selected[k]!=selected["r"]}
                assert p["alternatives_checked"]==len(offsets[axis]) and p["different_selection_count"]==len(differs)
                for direction,sign in [("earlier",-1),("later",1)]:
                    nearest=min((abs(x) for x in differs if x*sign>0),default=None)
                    w=p["nearest_change"].get(direction)
                    assert (nearest is None)==(w is None)
                    if w:assert w["shift_ms"]==sign*nearest and w["selection"]==selected[differs[sign*nearest]]
            print(base,radius,summary["config_name"],"alternatives",[p["alternatives_checked"] for p in summary["presses"]],"changed",[p["different_selection_count"] for p in summary["presses"]])
up=ex/"upstream"
for b,log in [("links-root.obf","links-log.json"),("actions-projection.obf","actions-log.json")]:
    report=json.loads(subprocess.check_output([sys.executable,str(app/"replay.py"),str(up/b),str(up/log),str(up/"100.json"),str(up/"120.json"),"--json"]))
    runs=[(r["id"],r["selection"],r["modeled_output"]["status"],r["matches_logged_output"]) for g in report["simulated_runs"] for r in g["trials"]]
    assert any(s and status=="unmodeled" and match is None for _,s,status,match in runs)
    print(b,runs)
