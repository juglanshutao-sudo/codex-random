"""CLI contracts and endpoint examples."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
def invoke(*args):
    return subprocess.run([sys.executable, "-B", "clock.py", *map(str,args)], cwd=ROOT, text=True, capture_output=True)
def run(label, expected, *args):
    p = invoke(*args)
    assert p.returncode == expected, (label, p)
    row = json.loads(p.stdout) if p.stdout.strip().startswith("{") and p.stdout.strip().endswith("}") and len(p.stdout.splitlines()) > 1 and p.stdout.startswith("{\n") else None
    print(json.dumps({"test":label, "exit":p.returncode, "result":p.stderr.strip() or
                      (row and (row.get("status") or row.get("initial_status"))) or p.stdout.strip().splitlines()[-1]}))
    return row

with tempfile.TemporaryDirectory() as d:
    d=Path(d)
    a,b,p = "examples/after.json","examples/before.json","demo/after.policy.json"
    assert run("schedule budget",0,"check",a,"--schedule-budget","39")["status"]=="UNKNOWN"
    assert run("game budget",0,"check",a,"--game-budget","3")["status"]=="UNKNOWN"
    run("policy from another network",2,"replay",b,p,"--all")
    run("outside interval",2,"replay",a,p,"--durations",'{"Ready":7}')
    source = (ROOT/"demo/ready4.jsonl").read_text()
    for label,src in [
        ("miss latest tick",source.replace('["Ready"]',"[]")),
        ("premature EOF",source.splitlines()[0]+"\n"),
        ("double signal",source.replace('["Ready"]','["Ready","Ready"]')),
        ("extra tick",source+source.splitlines()[0]+"\n"),
        ("wrong clock",source.replace('"tick": 2','"tick": 3')),
        ("signal before minimum",source.replace('"tick": 1, "observe": []','"tick": 1, "observe": ["Ready"]')),
    ]:
        (d/"o").write_text(src)
        run(label,2,"dispatch",a,p,"--observations", d/"o")
    for label,edit in [
        ("fractional horizon",lambda x:x.update(horizon=2.5)),
        ("boolean duration",lambda x:x["links"][0].update(min=True)),
        ("zero duration",lambda x:x["links"][0].update(min=0)),
        ("cyclic activation",lambda x:x["links"][0].update(start="Ready")),
        ("unknown endpoint",lambda x:x["rules"][0].update(to="Typo")),
        ("duplicate event",lambda x:x.update(controls=["Ready"])),
    ]:
        net=json.loads((ROOT/a).read_text())
        edit(net)
        (d/"n").write_text(json.dumps(net))
        run(label,2,"check",d/"n")
    run("origin only",0,"check","examples/origin.json")
    run("interactive transcript source",0,"dispatch",a,p,"--observations","demo/ready4.jsonl")
