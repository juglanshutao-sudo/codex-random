"""Independent integer histogram/CDF oracle against the interface model; standard library."""
import json
from collections import Counter
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[1]
source = """const g=require('./engine.js');console.log(JSON.stringify({faces:g.dice.map(d=>d.faces),raw:g.dice.map((_,i)=>g.dice.map((_,j)=>g.chance(i,j))),redraw:g.dice.map((_,i)=>Array.from({length:12},(_,k)=>g.redrawChance(i,k+1)))}));"""
engine = json.loads(subprocess.check_output(["node", "-e", source], cwd=root))
catalog = [[2,2,3,10,10,10], [1,1,9,9,9,12], [5,5,6,8,8,8], [4,4,7,7,7,11]]
assert engine["faces"] == catalog
matrix = []
for i, ours in enumerate(catalog):
    lhs = Counter(ours)
    counts = []
    for j, rival in enumerate(catalog):
        rhs = Counter(rival)
        strict = sum(n * sum(rhs[x] for x in range(1, face)) for face, n in lhs.items())
        equal = sum(n * rhs[face] for face, n in lhs.items())
        counts.append({"wins": strict, "ties": equal, "losses": 36 - strict - equal})
        assert 2 * strict + equal == engine["raw"][i][j]
    matrix.append(counts)
    for target in range(1,13):
        numerator = 2 * sum(lhs[f] for f in range(target+1,13)) + lhs[target]
        assert numerator == engine["redraw"][i][target-1]
print(json.dumps({"pairings":16,"conditional_targets":48,"strict_outcomes":matrix},indent=2))
