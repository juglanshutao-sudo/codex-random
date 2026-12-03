"""Independent SCXML control probes by /root/systems_panel. Optional project-root argument."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]


def run(*flags, opts=()):
    result = subprocess.run([sys.executable,*opts,"-B",str(root/"region_step.py"),str(model),"--json",*flags],capture_output=True,timeout=5)
    trace.write_bytes(result.stdout)
    return result.returncode,json.loads(trace.read_text())


def set_model(body):
    model.write_text('<scxml xmlns="http://www.w3.org/2005/07/scxml" version="1.0">'+body+'</scxml>')


with tempfile.TemporaryDirectory() as directory:
    d=Path(directory)
    model,trace=d/"sample.scxml",d/"report.json"
    set_model('<state id="waiting"><onentry><raise event="pulse"/></onentry><transition event="pulse" target="steady"/></state><state id="steady"><transition event="pulse" target="wrong"/></state><final id="wrong"/>')
    for opts in ([],["-O"]):
        rc,report=run(opts=opts)
        print("single pulse",opts,rc,report["status"],report["leaves"],[(s["kind"],s["event"],s["queue_after"]) for s in report["macros"][0]["steps"]])
    set_model('<parallel id="mix"><state id="a"><state id="a1"><transition event="bar.*" target="a2"/></state><state id="a2"/></state><state id="b"><state id="b1"><transition event="bar" target="b2"/></state><state id="b2"/></state></parallel>')
    rc,report=run("--event","bark","--event","bar.down")
    row=report["macros"][2]["steps"][0]
    print("parallel prefix",rc,report["macros"][1]["after"],row["selected"],[(a["op"],a.get("state")) for a in row["ops"]],report["leaves"])
    assert report["macros"][1]["after"]==["a1","b1"] and report["leaves"]==["a2","b2"]
    set_model('<state id="s"><transition target="s"/></state>')
    rc,report=run("--limit","1","--event","later")
    print("limit",rc,report["leaves"],report["unconsumed"],report["macros"][0]["steps"][-1]["blocked"])
    set_model('<state id="s"><history id="prev"/></state>')
    print("unsupported",run())
    set_model('<state id="idle"><transition/></state>')
    rc,report=run("--limit","2")
    print("transition without event or target",rc,report["status"],report.get("error"))
