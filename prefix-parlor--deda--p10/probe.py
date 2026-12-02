"""Pre-flight topology probe. No dependency on the implementation under test."""
from collections import defaultdict
from pathlib import Path
import json

def inspect(words):
    eligible = {word for word in words if len(word) >= 4}
    edges = defaultdict(set)
    for word in sorted(eligible):
        for pos, letter in enumerate(word):
            prefix = word[:pos]
            if prefix in eligible:
                break
            edges[prefix].add(letter)
    return {p: ''.join(sorted(children)) for p, children in sorted(edges.items())
            if len(children) > 1}

if __name__ == '__main__':
    lines = Path(__file__).with_name('lexicon.txt').read_text().splitlines()
    words = sorted(w for line in lines if not line.startswith('#') for w in line.split())
    eligible = [w for w in words if len(w) >= 4]
    baseline = {next(w for w in eligible if w[0] == c) for c in {w[0] for w in eligible}}
    branches = inspect(words)
    print(json.dumps({'house_entries': len(words), 'eligible': len(eligible),
                      'openings': len(branches['']), 'branch_nodes': len(branches),
                      'deep_branches': sum(len(p) >= 3 for p in branches),
                      'baseline_branches': inspect(baseline), 'branches': branches}, indent=2))
