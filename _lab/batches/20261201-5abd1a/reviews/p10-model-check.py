"""Independent model check by enumeration of labeled grain-index permutations."""
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys

root = Path(sys.argv[1]).resolve()
js = """const e=require(process.argv[1]); const masks=[1,6,4];
console.log(JSON.stringify(e.cases.map((c,i)=>[c.mixes,e.belief(i,masks),e.forecast(i,masks)])));"""
results = json.loads(subprocess.check_output(["node", "-e", js, str(root / "engine.js")]))

def entropy(weights):
    return -sum(p * math.log2(p) for p in weights if p)

def probs(counts):
    return [x / sum(counts) for x in counts]

for i, (recipes, posterior, forecast) in enumerate(results):
    mass = [0, 0, 0]
    hits = [[0, 0, 0], [0, 0, 0]]
    for j, recipe in enumerate(recipes):
        grains = [grain for grain, count in enumerate(recipe) for _ in range(count)]
        for a, b, c, d in itertools.permutations(range(12), 4):
            if grains[a] != 0 or grains[b] == 0 or grains[c] != 2:
                continue
            mass[j] += 1
            for lens, target in enumerate([0, 2]):
                hits[lens][j] += grains[d] == target
    assert all(math.isclose(x, y) for x, y in zip(posterior, probs(mass)))
    for lens, found in enumerate(hits):
        misses = [m - h for m, h in zip(mass, found)]
        chance = sum(found) / sum(mass)
        gain = entropy(probs(mass)) - chance * entropy(probs(found)) - (1 - chance) * entropy(probs(misses))
        assert abs(forecast[lens]["hit"] - chance) < 1e-12
        assert abs(forecast[lens]["gain"] - gain) < 1e-12
    print("round", i + 1, "belief and both forecast branches agree to 1e-12")
