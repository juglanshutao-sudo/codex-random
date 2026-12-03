"""Early feasibility probe by exhaustive accent positions (no production imports)."""
from itertools import combinations
import json
import re


def hits(n, marked, count, tail, prep, locked=()):
    return [points for points in combinations(marked, count)
            if points[0] > prep
            and all(b - a - 1 <= tail for a, b in zip(points, (*points[1:], n + 1)))
            and set(locked).issubset(points)]


cases = [hits(3, [1], 1, 2, 0), hits(2, [2], 1, 2, 1), hits(1, [1], 1, 2, 1),
         hits(4, [2, 3, 4], 2, 1, 0), hits(4, [2, 3, 4], 2, 1, 0, [2])]
assert cases == [[(1,)], [(2,)], [], [(2,3),(2,4),(3,4)], [(2,3),(2,4)]]
s = 'me(j)lo(i)dy(h)'
assert re.findall(r'([a-z]+)\(([a-m]+)\)', s) == [('me','j'),('lo','i'),('dy','h')]
print(json.dumps({"status": "pass", "accent_positions_one_based": cases, "gabc_word": s}, indent=2))
