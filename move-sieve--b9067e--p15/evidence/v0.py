from collections import deque

points = "ABCD"
rotate, swap = "BCDA", "BACD"

def then(a, b):
    return "".join(b[points.index(x)] for x in a)

def close(moves):
    todo = deque([points])
    seen = {points}
    while todo:
        for move in moves:
            result = then(todo[0], move)
            if result not in seen:
                seen.add(result)
                todo.append(result)
        todo.popleft()
    return seen

ab, ba = then(rotate, swap), then(swap, rotate)
assert (ab, ba) == ("ACDB", "CBDA")
assert then(then(ab, swap), swap) == ab
assert len(close([rotate, swap])) == 24
cyclic = close([rotate])
assert set(p[0] for p in cyclic) == set(points)
assert {p[1] for p in cyclic if p[0] == "A"} == {"B"}
assert "ACBD" not in cyclic
print(f"rotate then swap={ab}, swap then rotate={ba}; S4 closure=24")
print("C4 target ACBD: A reachable, then C outside stabilizer orbit {B}")
