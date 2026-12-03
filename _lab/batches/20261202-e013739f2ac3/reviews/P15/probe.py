"""CLI probes for exact one-player game families and JSON certificate exchange."""
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

def run(*args, env=None):
    return subprocess.run([sys.executable, "-B", "game.py", *args], capture_output=True, env=env)
def textresult(p):
    return (p.returncode, (p.stdout or p.stderr).decode("utf8", errors="replace")[:240].strip())

for args in (("check","examples/crossroads.json","examples/crossroads.cert.json"),
             ("check","examples/hidden-cycle.json","examples/false-cert.json"),
             ("solve","examples/broken.json")):
    print(*args, textresult(run(*args)))

with TemporaryDirectory() as folder:
    arena = Path(folder)/"a.json"
    cert = Path(folder)/"c.json"
    for n in (256,512,1024,2048):
        rows = [{"id":str(i),"priority":1,"owner":1,"edges":[str(i+1)]} for i in range(n-1)]
        rows.append({"id":"sink","priority":2,"owner":0,"edges":["sink"]})
        rows[-2]["edges"]=["sink"]
        arena.write_text(json.dumps({"vertices":rows}))
        theorem = {r["id"]:0 for r in rows} # every path deterministically ends at even sink
        good = {"convention":"max-even","winner":theorem,"move":{"sink":"sink"}}
        cert.write_text(json.dumps(good))
        t = monotonic()
        q = run("check",str(arena),str(cert))
        elapsed = monotonic()-t
        print("chain", n, q.returncode, json.loads(q.stdout)["valid"], "time", round(elapsed,3))
    # Add one legal odd self-loop to a middle vertex, keeping its original edge.
    # Only it and its strict ancestors can reach the self-loop.
    pivot = n//2
    rows[pivot]["edges"].append(str(pivot))
    arena.write_text(json.dumps({"vertices":rows}))
    result = run("solve",str(arena))
    sol = json.loads(result.stdout)
    wrong = [r["id"] for i,r in enumerate(rows) if sol["winner"][r["id"]] != int(i<=pivot)]
    q = run("check",str(arena),str(cert))
    print("one odd choice",n,"solve",result.returncode,"wrong",len(wrong),"odd",sum(sol["winner"].values()),
          "false cert",textresult(q))
    # UTF-8 JSON sent over a pipe with an explicitly ASCII Python stdio codec.
    for vertex, changes in (("灯",{"PYTHONIOENCODING":"ascii"}),("\ud800",{})):
        arena.write_text(json.dumps({"vertices":[{"id":vertex,"owner":0,"priority":0,"edges":[vertex]}]}))
        p = run("solve",str(arena), env={**os.environ, **changes})
        success = p.returncode == 0 and json.loads(p.stdout)["winner"] == {vertex:0}
        print("escaped id",ascii(vertex), "codec", changes.get("PYTHONIOENCODING","default"),
              "exit", p.returncode, "roundtrip",success, "traceback", b"Traceback" in p.stderr)
