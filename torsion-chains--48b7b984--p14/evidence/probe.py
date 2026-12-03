import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from smith import element_order, lift_filling, push_query, smith

for a, n, z, ds, k in [
    ([[4, 0], [0, 6]], 2, [1, 1], [2, 12], 12),
    ([[-4], [0]], 1, [2, -1], [4], None),
    ([[0, 0]], 2, [0], [], 1), ([], 2, [], [], 1), ([[]], 0, [1], [], None)
]:
    d, ops = smith(a, n)
    y = push_query(z, ops)
    order = element_order(d, y)
    b = lift_filling(d, y, order, n, ops) if order else None
    assert (ds, k) == (d, order)
    if b is not None:
        assert [sum(x*y for x, y in zip(row, b)) for row in a] == [order*x for x in z]
    print(json.dumps(dict(A=a, columns=n, z=z, diagonal=d, operations=ops, y=y, order=order, original_filling=b)))
