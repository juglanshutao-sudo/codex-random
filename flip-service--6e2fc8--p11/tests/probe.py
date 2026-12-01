"""Independent first probe of reachability, diameter and a return path."""
from collections import deque
from math import factorial

def build(count):
    goal = tuple(range(1, count + 1))
    result = {goal: 0}
    queue = deque([goal])
    while queue:
        order = queue.popleft()
        for depth in range(1, count + 1):
            child = tuple(-v for v in reversed(order[:depth])) + order[depth:]
            if child not in result:
                result[child] = result[order] + 1
                queue.append(child)
    return result

if __name__ == "__main__":
    for n in (3, 4, 5, 6):
        dist = build(n)
        assert len(dist) == factorial(n) * 2 ** n
        print(f"{n} plates: {len(dist)} states; largest shortest path {max(dist.values())}")
    print("Opening ticket distance:", build(4)[(-2,3,-1,4)])
