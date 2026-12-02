"""Frozen scenario generator for the protocol. IDs are rows * width + column."""
import random
from routes import Grid, dijkstra, distance


CONDITIONS = ("primary", "bridge", "sparse", "global", "equal")


def make_trace(condition, seed):
    if condition not in CONDITIONS:
        raise ValueError(f'unknown condition {condition}')
    width = 32 if condition == 'primary' else 16
    start, goal = 0, width ** 2 - 1
    weight_rng = random.Random(seed)
    rng = random.Random(seed + 100000)
    edges = {}
    for a in range(goal + 1):
        x, y = a % width, a // width
        neighbors = []
        if x + 1 < width:
            neighbors.append(a + 1)
        if y + 1 < width:
            neighbors.append(a + width)
        for b in neighbors:
            if condition == 'bridge' and x == width // 2 - 1 and b == a + 1 and y != width // 2:
                continue
            edges[a, b] = 1 if condition == 'equal' else weight_rng.randint(1, 5)

    def scenario():
        return dict(width=width, height=width, start=start, goal=goal,
                    edges=[[a, b, w] for (a, b), w in edges.items()])

    path = dijkstra(Grid(scenario())).path
    route = [tuple(sorted(pair)) for pair in zip(path, path[1:])]
    if condition == 'sparse':
        protected = set(route)
        edges = {pair: weight for pair, weight in edges.items()
                 if pair in protected or weight_rng.random() >= .30}
    events = []
    for i in range(24 if condition == 'primary' else 6):
        if condition == 'global':
            changed = [[a, b, w + (1 + (a + b + i) % 5)] for (a, b), w in edges.items()]
        elif condition == 'bridge':
            a = (width // 2) * width + width // 2 - 1
            changed = [[a, a + 1, None]]
        else:
            if i % 2 == 0:
                a, b = rng.choice(route)
            else:
                center = rng.choice(path)
                near = [edge for edge in edges if
                        min(distance(center, v, width) for v in edge) <= 2]
                a, b = rng.choice(near)
            changed = [[a, b, None]]
        events.append(dict(name=f'change-{i+1}', set=changed))
        events.append(dict(name=f'restore-{i+1}',
                           set=[[a, b, edges[a, b]] for a, b, _ in changed]))
    return dict(**scenario(), events=events)
