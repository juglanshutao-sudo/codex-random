"""Small V0 probe; stdlib only."""
import json
import math


def find(direction):
    costs = {58: 0}
    parents = []
    for y in range(1, 85):
        choices = {}
        previous = {}
        for x in ([58] if y == 84 else range(49, 68)):
            possible = [(costs[q] + 0.1 * abs(q - x), q) for q in costs if abs(q - x) <= 1]
            if possible:
                cost, previous[x] = min(possible)
                choices[x] = cost + abs(math.sin((x - 58) / 5 - y / 8 * direction)) + .005 * abs(x - 58)
        costs = choices
        parents.append(previous)
    path = [58]
    for row in reversed(parents):
        path.append(row[path[-1]])
    return path[::-1]


a, b = find(1), find(-1)
result = dict(rows_changed=sum(x != y for x, y in zip(a,b)), max_departure=max(abs(x-58) for x in a),
              endpoints=[a[0], a[-1]], union_pixels=sum(sum(int((x < v) != (x >= v)) for x in range(120)) for v in a))
assert result["rows_changed"] >= 20 and result["endpoints"] == [58,58] and result["union_pixels"] == 10200
print(json.dumps(result, indent=2))
