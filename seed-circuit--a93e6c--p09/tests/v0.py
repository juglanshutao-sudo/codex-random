"""V0 handwritten paper-oracle port, predates the production rules engine."""
import json

start = [3, 1, 4, 2, 2, 3, 1, 4]
rows = []
for i, n in enumerate(start):
    b = start.copy()
    b[i] = 0
    dest = [(i + k) % 8 for k in range(1, n + 1)]
    for j in dest:
        b[j] += 1
    end = dest[-1]
    take = b[end] - 1 if 2 <= b[end] <= 4 else 0
    b[end] -= take
    assert sum(b) + take == sum(start)
    rows.append(dict(origin=i, path=dest, board=b, take=take))
assert rows[0]['board'] == [0, 2, 5, 1, 2, 3, 1, 4]
assert len({r['take'] for r in rows}) >= 2
assert len({tuple(r['board']) for r in rows}) == 8
print(json.dumps(dict(start=start, openings=rows), indent=2))
