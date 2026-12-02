"""V0 reachability probe, deliberately independent from the final parser."""

from collections import deque

edges = [
    ("fare-in", "E", "H", 6),
    ("lift-east", "H", "P", 5),
    ("lift-west", "H", "P", 5),
    ("stairs", "H", "P", 2),
]


def witness(start, goal, closed, step_free):
    queue = deque([(start, [])])
    seen = {start}
    while queue:
        node, path = queue.popleft()
        if node == goal:
            return path
        for name, a, b, mode in edges:
            if (
                a == node
                and b not in seen
                and name not in closed
                and not (step_free and mode == 2)
            ):
                queue.append((b, path + [name]))
                seen.add(b)
    return None


for closed in ([], ["lift-east"], ["lift-east", "lift-west"]):
    print(
        closed,
        "in step-free",
        witness("E", "P", closed, True),
        "out step-free",
        witness("P", "E", closed, True),
        "in unrestricted",
        witness("E", "P", closed, False),
    )
