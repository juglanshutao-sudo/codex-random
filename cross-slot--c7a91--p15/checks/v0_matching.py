"""Independent exhaustive assignment enumeration for small bipartite graphs."""
import itertools
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from matching import maximum_matching

slots, words = 'WXYZ', ['ELM', 'OAK', 'ASH']
histogram = [0] * 4
for mask in range(1 << (len(slots) * len(words))):
    domains = {s: {w for j, w in enumerate(words) if mask & (1 << (i * 3 + j))}
               for i, s in enumerate(slots)}
    best = 0
    for choices in itertools.product(*[[None, *sorted(ws)] for ws in domains.values()]):
        used = [w for w in choices if w is not None]
        if len(set(used)) == len(used):
            best = max(best, len(used))
    result = maximum_matching(domains)
    assert result['size'] == best, (mask, domains, result)
    pairs = result['assignment']
    assert len(set(pairs.values())) == len(pairs) == best
    assert all(w in domains[s] for s, w in pairs.items())
    hall = result['hall']
    neighborhood = set().union(*(domains[s] for s in hall['slots']))
    assert sorted(neighborhood) == hall['words']
    assert len(hall['slots']) - len(neighborhood) == hall['shortage'] > 0
    histogram[best] += 1
print(json.dumps({'experiment':'all four-slot, three-word bipartite graphs',
                  'graphs':sum(histogram),'graph_count_by_oracle_maximum_size':histogram,
                  'checked':'maximum size, assignment edges, distinct words, exact deficient neighborhood',
                  'three_slots_two_words':maximum_matching({s:words[:2] for s in slots[:3]})},
                 indent=2))
