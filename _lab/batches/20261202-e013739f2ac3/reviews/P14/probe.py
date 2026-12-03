"""Run in a frozen P14 project directory with python3 -B."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

def run(*args):
    return subprocess.run([sys.executable, "-B", "simulate.py", *args], capture_output=True, text=True)

for model, sched in (("settlement","cascade"),("settlement","anti-first"),("suppress","suppress-order")):
    p = run(f"examples/{model}.json", "--schedule", f"examples/{sched}.json", "--json")
    d = json.loads(p.stdout)
    print(sched, p.returncode, d["match"], d["optimistic"]["state"], len(d["optimistic"]["events"]),
          {x:sum(r["action"]==x for r in d["trace"]) for x in ["undo","send-","hold-","annihilate"]})
with TemporaryDirectory() as folder:
    model = Path(folder) / "model.json"
    sched = Path(folder) / "sched.json"
    good = {"horizon":5,"initial":{"p":2,"q":10},"rules":{
        "put":{"op":"set"},
        "branch":{"op":"add","send":{"to":"q","kind":"put","delay":1,"value":"state","at_least":5}}},
        "roots":[{"id":"z","t":3,"to":"p","kind":"branch","value":2},
                 {"id":"x","t":1,"to":"p","kind":"put","value":5},
                 {"id":"y","t":3,"to":"p","kind":"branch","value":-1}]}
    model.write_text(json.dumps(good))
    # x at t1 -> 5; at t3 lexical y first -> 4, suppress; z -> 6, emit child.
    rows = [(1,"x","p","put",5,2,5),(3,"y","p","branch",-1,5,4),
            (3,"z","p","branch",2,4,6),(4,"z/0","q","put",6,10,6)]
    mismatches = undos = 0
    for seed in range(31):
        p = run(str(model), "--seed", str(seed), "--json")
        d = json.loads(p.stdout)
        actual = [tuple(r[k] for k in ("t","id","lp","kind","value","before","after"))
                  for r in d["optimistic"]["events"]]
        mismatches += actual != rows or d["optimistic"]["state"] != {"p":6,"q":6} or p.returncode != 0
        undos += sum(r["action"] == "undo" for r in d["trace"])
    print("31 schedules mismatch", mismatches, "undos", undos)
    sched.write_text(json.dumps([["deliver","+x"],["run","p"],["deliver","+x"]]))
    p = run(str(model), "--schedule", str(sched))
    print("invalid third command", p.returncode, repr(p.stderr), "stdout", repr(p.stdout))
    model.write_text('{"horizon":0,"initial":{"p":0},"rules":{"r":{"op":"set","op":"add"}},"roots":[{"id":"a","t":0,"to":"p","kind":"r","value":9}]}'.replace('"p":0','"p":5'))
    p = run(str(model), "--json")
    state = json.loads(p.stdout)["optimistic"]["state"] if p.stdout else None
    print("duplicate op", p.returncode, state, repr(p.stderr))
    p = run("examples/settlement.json","--limit","1")
    print("budget", p.returncode, repr(p.stderr))
