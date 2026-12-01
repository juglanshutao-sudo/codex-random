"""Acceptance through the public CLI and an independent event-queue replay."""
import csv
import heapq
import io
import itertools
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory

import standby

ROOT = Path(__file__).resolve().parent
def cli(*args, ok=True):
    result = subprocess.run([sys.executable, "-B", "standby.py", *map(str,args)], cwd=ROOT,
                            text=True, capture_output=True)
    assert result.returncode == (0 if ok else 2), (args,result.stdout,result.stderr)
    return result.stdout if ok else result.stderr


def replay(cues, gos):
    """Model parallel countdowns as discrete trigger/action/end events."""
    events = []
    counter = itertools.count()
    def post(t, phase, i):
        heapq.heappush(events,(t,next(counter),phase,i))
    for i,r in enumerate(cues):
        if r["id"] in gos:
            post(gos[r["id"]], "trigger", i)
    observed = {}
    while events:
        t, _, event, i = heapq.heappop(events)
        c = cues[i]
        observed[c["id"], event] = t
        if event == "trigger":
            post(t+c["pre"], "start", i)
            if c["next"] == "continue":
                post(t+c["post"], "trigger", i+1)
        elif event == "start":
            post(t+c["duration"], "end", i)
        elif c["next"] == "follow":
            post(t, "trigger", i+1)
    return observed


def test():
    example = "examples/qlab-sequences.csv"
    rows = json.loads(cli("run", example, "--go", "1=0","--go","21=10","--format","json"))["cues"]
    assert [r["trigger_ms"] for r in rows] == [0,3000,4000,10000,10000,15000]
    assert rows[4]["start_ms"] == 13000
    rng = random.Random(616)
    for _ in range(200):
        n = rng.randint(1,18)
        cues = []
        go = {}
        for i in range(n):
            key = str(i+1)
            if i == 0 or cues[-1]["next"] == "manual":
                go[key] = i*120  # Subsequent calls can overtake the previous sequence.
            mode = rng.choice(["manual","follow","continue"]) if i < n-1 else "manual"
            cues.append(dict(id=key,label=key,point="",pre=rng.randrange(5)*100,
                             duration=rng.randrange(8)*80,post=rng.randrange(4)*100 if mode=="continue" else 0,next=mode))
        report = standby.run(cues,go,{})
        observed = replay(cues,go)
        for r in report["cues"]:
            for phase in ("trigger","start","end"):
                assert observed[r["id"],phase] == r[phase+"_ms"]
        head = rng.choice(list(go))
        offset = go[head]
        partial = standby.run(cues,{k:v for k,v in go.items() if k != head},{})
        for r, original in zip(partial["cues"],report["cues"]):
            if r["relative_to"] == head:
                for phase in ("trigger_ms","start_ms","end_ms"):
                    assert original[phase] == offset + r[phase]
            else:
                assert r == original
        overlaps = {tuple(p["ids"]) for p in report["overlaps"]}
        for a,b in itertools.combinations(cues,2):
            x,y = a["id"],b["id"]
            expected = max(observed[x,"start"],observed[y,"start"]) < min(observed[x,"end"],observed[y,"end"])
            assert ((x,y) in overlaps) == expected
    sheet = "examples/platform.csv"
    opts = ["--go","S10=0","--go","LX30=22"]
    output = cli("run", sheet, *opts,"--format","csv")
    data = list(csv.DictReader(io.StringIO(output)))
    assert data[4]["relative_to"] == "S20" and data[5]["trigger_ms"] == "3250"
    delta = json.loads(cli("compare",sheet,sheet,"--before-go","S10=0","--after-go","S10=0",
                           "--after-duration","LX11=5","--format","json"))
    assert [x["id"] for x in delta] == ["LX11","V12"]
    assert delta[1]["fields"]["trigger_ms"]["delta_ms"] == 1500
    assert "manual sequence head" in cli("run",sheet,"--go","LX11=1",ok=False)
    assert "earlier recorded" in cli("run",sheet,"--go","S10=3","--go","LX30=2",ok=False)
    assert "expected seconds" in cli("run",sheet,"--go","S10=1.0001",ok=False)
    with TemporaryDirectory() as temp:
        temp = Path(temp)/"reorder.csv"
        lines = (ROOT/sheet).read_text().splitlines()
        # Swapping two automatic cues changes both predecessors and the next manual head.
        lines[2],lines[3] = lines[3],lines[2]
        temp.write_text("\n".join(lines)+"\n")
        changes = json.loads(cli("compare",sheet,temp,"--format","json"))
        assert {c["id"] for c in changes} >= {"V12","LX11","S20"}
        temp.write_text("\n".join(lines+[lines[-1]])+"\n")
        assert "duplicate cue ID" in cli("run",temp,ok=False)
    print("PASS • 2 official sequences, 200 seeded event replays with overlaps and withheld calls,")
    print("       CSV export, duration impact, order counterexample and input rejection.")


if __name__ == "__main__":
    test()
