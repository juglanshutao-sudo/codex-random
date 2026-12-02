"""Wall-clock CLI comparison on a reproducible, generated journal."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from time import perf_counter

HERE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", action="store_true")
    baseline = ap.parse_args().baseline
    n, revisions, queries, repeats = 257, 95, 12, 3
    events = [dict(op="init", id="v0", values=list(range(n)))]
    for k in range(1,revisions+1):
        edits = [[(17*k+j)%n,k*100+j] for j in range(8)]
        events.append(dict(op="edit", id=f"v{k}", parent=f"v{k-1}", changes=edits))
    requests = [["show",f"v{(k*23)%len(events)}"] for k in range(queries)]
    expected, current = {}, []
    for ev in events:
        if ev["op"] == "init":
            current = ev["values"].copy()
        else:
            for i,v in ev["changes"]:
                current[i] = v
        expected[ev["id"]] = current.copy()
    answers = [expected[q[1]] for q in requests]
    with tempfile.TemporaryDirectory() as tmp:
        db = str(Path(tmp)/"test.db")
        def cli(name,*args,stdin=None):
            called = subprocess.run([sys.executable,"-B",str(HERE/"branch_array.py"),name,db,*args],
                                    input=stdin,capture_output=True,text=True,check=True)
            return json.loads(called.stdout)
        cli("import","-",stdin=json.dumps(events))
        modes = ["separate"] if baseline else ["separate","batch"]
        for repeat in range(repeats):
            for mode in modes[::1 if repeat%2==0 else -1]:
                start = perf_counter()
                if mode == "separate":
                    results = [cli(*q) for q in requests]
                    replay = queries*len(events)
                else:
                    response = cli("batch","-",stdin=json.dumps(requests))
                    results = response["results"]
                    replay = response["replayed_events"]
                    assert replay == len(events)
                elapsed = perf_counter() - start
                assert results == answers
                print(json.dumps(dict(repeat=repeat+1,mode=mode,n=n,history_events=len(events),
                                      queries=queries,replayed_events=replay,
                                      seconds=round(elapsed,6),matches_oracle=True)))


if __name__ == "__main__":
    main()
