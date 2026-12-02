"""Read-only loop ID differential against full ledger at each prefix."""
import json, subprocess, sys
from pathlib import Path
app, example = sys.argv[1:]
def run(path, *args):
    p = subprocess.run([sys.executable, "-B", app, path, *map(str,args)], capture_output=True)
    return p.returncode, json.loads(p.stdout)
checks = 0
for filename in ["stacked.k", example]:
    lines = Path(filename).read_text().split("\n")
    if not lines[-1]:
        lines.pop()
    for at in range(0,len(lines)+1):
        rc, full = run(filename, "--at", at)
        assert rc == 0
        loops = {x["id"]:x for x in full["loops"]}
        for ident in [*loops, len(loops)+1]:
            rc, partial = run(filename, "--at", at, "--loop", ident)
            trace = partial["trace"]
            if ident not in loops:
                assert rc == 1 and not trace["found"]
                continue
            assert rc == 0
            parents = set(loops[ident]["parents"])
            for i in range(ident-1, 0, -1):
                if i in parents:
                    parents.update(loops[i]["parents"])
            chain = [ident]
            while loops[chain[-1]]["end"] and loops[chain[-1]]["end"]["reason"]=="knit":
                chain.append(loops[chain[-1]]["end"]["child"])
            assert trace["ancestors"] == sorted(parents)
            assert trace["successor_chain"] == chain
            end = loops[chain[-1]]
            pos = end["moves"][-1]["dst"] if end["moves"] else end["needle"]
            assert trace["terminal"] == {"id":end["id"],"needle":pos,"status":"dropped" if end["end"] else "held"}
            assert trace["loops"] == [loops[i] for i in sorted(parents) + chain]
            assert all(x["text"] == lines[x["line"]-1] for x in trace["sources"])
            checks += 1
print(f"{checks} independently reconstructed nonempty loop-ID/prefix reports passed, plus absent IDs")
