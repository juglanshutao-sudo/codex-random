"""Frame-by-frame oracle for the first executable union prototype."""
import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from spans import union

small = [(start, end) for start in range(6) for end in range(start + 1, 7)]
checked = 0
for size in range(4):
    for spans in itertools.combinations_with_replacement(small, size):
        expected = {n for start, end in spans for n in range(start, end)}
        actual = union(spans)
        copied = [n for start, end in actual for n in range(start, end)]
        assert copied == sorted(expected)
        assert all(a[1] < b[0] for a, b in zip(actual, actual[1:]))
        checked += 1
print(f"checked={checked} domain=[0,6) maximum_requests=3")
print("requests", [(1, 4), (3, 6), (1, 4)], "pulls", union([(1, 4), (3, 6), (1, 4)]))
