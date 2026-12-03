"""One-dimensional straight used before designing campaign tracks."""
from collections import deque
from fractions import Fraction

def fastest(lock):
    queue = deque([(0, 1, [])])
    seen = set()
    while queue:
        x, speed, history = queue.popleft()
        if x >= 5:
            return history
        if len(history) >= 8 or (x, speed, bool(history)) in seen:
            continue
        seen.add((x, speed, bool(history)))
        for a in ((0,) if lock == "X" and not history else (1, 0, -1)):
            new = speed + a
            if 0 <= x + new <= 12:
                queue.append((x + new, new, history + [a]))
    raise AssertionError("no route")

if __name__ == "__main__":
    for axis in ["X", "Y"]:
        path = fastest(axis)
        print(axis, "lock:", len(path), "turns", path)
    assert len(fastest("X")) == len(fastest("Y")) + 1
    events = sorted((Fraction(x, 7), name) for x, name in [(5, "gate B"), (2, "gate A"), (6, "wall")])
    print("sweep:", events)
