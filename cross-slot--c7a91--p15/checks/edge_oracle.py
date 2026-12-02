"""Check every individually supported edge against all injective three-slot assignments."""
import itertools
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from matching import maximum_matching, supported_words

covered = edges = excluded = 0
for mask in range(4096):
    words = ['RED', 'OAK', 'INK', 'TEA']
    domains = {s: {w for j,w in enumerate(words) if (mask >> (s*4+j)) & 1} for s in range(3)}
    witness = maximum_matching(domains)
    if witness['hall']:
        continue
    truth = {s: set() for s in domains}
    for assignment in itertools.permutations(words, 3):
        if all(w in domains[s] for s,w in enumerate(assignment)):
            for s,w in enumerate(assignment):
                truth[s].add(w)
    actual = supported_words(domains,witness['assignment'])
    assert actual == truth, (mask,actual,truth)
    covered += 1
    edges += sum(map(len,truth.values()))
    excluded += sum(len(domains[s]-actual[s]) for s in domains)
print(json.dumps(dict(graphs=4096,coverable=covered,supported=edges,excluded=excluded)))
