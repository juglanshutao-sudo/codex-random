"""Final independent dense verifier and summary check. Run inside P14."""
from itertools import combinations, permutations
from pathlib import Path
import json
import subprocess
import sys
import tempfile
from statistics import median
from time import perf_counter

sys.path.insert(0,str(Path.cwd()))
from verify import check_peo


def literal_peo(adj, order):
    for i,v in enumerate(order):
        later = [w for w in order[i+1:] if w in adj[v]]
        if any(b not in adj[a] for a,b in combinations(later,2)):
            return False
    return True


def invoke(script,*args,stdin=None):
    return subprocess.run([sys.executable,"-B",script,*args],input=stdin,capture_output=True,text=True)


V = tuple(map(str, range(5)))
edges = list(combinations(V,2))
count = accepted = 0
for bits in range(1<<len(edges)):
    neighbors = {v:set() for v in V}
    for i,(a,b) in enumerate(edges):
        if bits & (1<<i):
            neighbors[a].add(b)
            neighbors[b].add(a)
    for ordering in permutations(V):
        try:
            check_peo(neighbors,ordering)
        except ValueError:
            answer = False
        else:
            answer = True
        assert answer == literal_peo(neighbors,ordering)
        count += 1
        accepted += answer
print("all 5-vertex graph and order pairs:",count,"accepted:",accepted,"mismatches: 0")

with tempfile.TemporaryDirectory() as directory:
    data = Path(directory)/"dense.json"
    size=512
    labels=[f"点 {i}" for i in range(size)]
    all_edges=list(combinations(labels,2))
    data.write_text(json.dumps({"vertices":labels,"edges":all_edges}))
    proof=invoke("atlas.py","solve",data)
    assert proof.returncode==0
    timings=[]
    for _ in range(3):
        before=perf_counter()
        checked=invoke("verify.py",data,"-",stdin=proof.stdout)
        timings.append(perf_counter()-before)
        assert checked.returncode==0
    summary=invoke("atlas.py","summary",data)
    assert summary.returncode==0 and "chordal=true" in summary.stdout
    print("K512 verifier CLI median of 3:",round(median(timings),3),"seconds")
    print("K512 summary bytes:",len(summary.stdout.encode()))
    print(summary.stdout.strip())
    # K512 minus one edge remains chordal. Any starting vertex adjacent to both
    # ends of the missing edge violates the clique condition at the first step.
    data.write_text(json.dumps({"vertices":labels,"edges":all_edges[1:]}))
    P=json.loads(proof.stdout)
    P["components"][0]["vertices"]=labels
    assert invoke("verify.py",data,"-",stdin=json.dumps(P)).returncode==0
    P["components"][0]["vertices"]=labels[2:]+labels[:2]
    forged=invoke("verify.py",data,"-",stdin=json.dumps(P))
    assert forged.returncode==2
    print("K512 minus one edge: alternate PEO accepted; first step with missing neighbor edge rejected")
    print(forged.stderr.strip())
