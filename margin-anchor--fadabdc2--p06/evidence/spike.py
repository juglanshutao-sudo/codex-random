"""Replay the V0 duplicate-deletion counterexample with the matching kernel."""
from pathlib import Path
import json
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from anchor import evaluate, occurrences

q = "the same phrase"
old = "Editor A: " + q + ".\nEditor B: " + q + "."
cases = [
    ("surviving duplicate", old, old.splitlines()[1], old.index(q), "", "", "review"),
    ("relocated original", old, "Postscript.\n"+old, old.index(q), "Editor A: ", ".", "confirmed"),
    ("two indistinguishable copies", q, q+" / "+q, 0, "", "", "ambiguous"),
    ("lost original", old, "Rewritten.", old.index(q), "", "", "lost"),
]
results = []
for name, source, new, at, pre, post, expected in cases:
    status, selected, indices, reason = evaluate(source, new, at, q, pre, post)
    assert status == expected, (name, status)
    results.append(dict(case=name, status=status, range_start=selected, candidates=indices, reason=reason))
assert list(occurrences("aaaa", "aa")) == [0, 1, 2]
print(json.dumps(results, indent=2))
