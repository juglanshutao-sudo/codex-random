"""Independent graph enumeration for the two-row directional turntable puzzle."""
import json
from collections import Counter, deque
from hashlib import sha256


def turn(state, port, sign):
    w = len(state) // 2
    ring = (port, port + 1, port + 1 + w, port + w)
    result = list(state)
    for i, cell in enumerate(ring):
        result[ring[(i + sign) % 4]] = state[cell]
    return ''.join(result)


def probe(width, directions):
    goal = ''.join(str(i + 1) for i in range(2 * width))
    distances = {goal: 0}
    queue = deque([goal])
    while queue:
        state = queue.popleft()
        for p, sign in enumerate(directions):
            pred = turn(state, p, -sign)
            if pred not in distances:
                distances[pred] = distances[state] + 1
                queue.append(pred)
    for s, depth in distances.items():
        if depth:
            assert any(distances[turn(s, p, d)] == depth - 1 for p, d in enumerate(directions))
    return dict(width=width, directions=directions, reached=len(distances),
                histogram=dict(sorted(Counter(distances.values()).items())),
                depth=max(distances.values()), certificate=sha256(
                    '\n'.join(f'{s}:{d}' for s,d in sorted(distances.items())).encode()).hexdigest())


if __name__ == '__main__':
    print(json.dumps([probe(3, [1,-1]), probe(4, [1,-1,1])], indent=2))
