"""From a frozen project directory, run python3 -B /path/to/probe.py."""
import itertools
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
import chorus

def cli(*args, source=""):
    p = subprocess.run([sys.executable, "-B", "chorus.py", *args], input=source,
                       text=True, capture_output=True)
    data = json.loads(p.stdout) if p.stdout else {}
    return p.returncode, data, p.stderr.strip()

for mode, source, *args in [
    ("project", "examples/dispatch.chor"),
    ("replay", "examples/dispatch.chor", "examples/retry.trace"),
    ("replay", "examples/dispatch.chor", "examples/cancel.trace"),
    ("replay", "examples/dispatch.chor", "examples/wrong-head.trace"),
    ("project", "examples/hidden.chor")
]:
    rc, data, msg = cli(mode, source, *args)
    print(source, *args, rc, {k: len(v["states"]) for k,v in data.get("machines", {}).items()},
          data.get("status", ""), len(data.get("steps", [])), msg)
source = """roles A B C
start first
first: A -> B { x: second }
second: A -> C { y: third }
third: B -> C { z: end }"""
actions = ["A ! B x", "B ? A x", "A ! C y", "C ? A y", "B ! C z", "C ? B z"]
constraints = [(0,1),(2,3),(4,5),(0,2),(1,4),(3,5)]
machines = chorus.project(source)
mismatches = valid = 0
for p in itertools.permutations(range(6)):
    predicted = all(p.index(a) < p.index(b) for a,b in constraints)
    try:
        chorus.replay(machines,"\n".join(actions[i] for i in p))
        ok = True
    except chorus.ProjectionError:
        ok = False
    valid += ok
    mismatches += (predicted != ok)
print("3-channel, 720 orders; accepted", valid, "mismatches", mismatches)
for sep in (":", " :"):
    for name in ("stage", "start", "roles"):
        rc, data, msg = cli("project", "-", source=f"roles A B\nstart {name}\n{name}{sep} A -> B {{ ok: end }}\n")
        print("state", repr(name+sep), rc, msg)
source = """roles A B C
start split
split: A -> B { loop: spin, exit: live }
spin: A -> B { again: spin }
live: B -> C { go: end }"""
print("silent-branch", cli("project", "-", source=source)[::2])
