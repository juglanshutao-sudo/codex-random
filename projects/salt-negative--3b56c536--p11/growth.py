"""Finite lattice diffusion-limited growth with an absorbing contact boundary."""
from random import Random

WIDTH, HEIGHT = 150, 180
MASKS = ("fault", "caldera", "shoals")
STEP_CAP = 1200


def segment(start, end):
    """A connected four-neighbour staircase between two integer endpoints."""
    x, y = start
    a, b = end
    dx, dy = abs(a - x), abs(b - y)
    sx, sy = (1 if a > x else -1), (1 if b > y else -1)
    yield x, y
    taken_x = taken_y = 0
    while (x, y) != (a, b):
        if taken_x < dx and (taken_y == dy or (2 * taken_x + 1) * dy <= (2 * taken_y + 1) * dx):
            x += sx
            taken_x += 1
        else:
            y += sy
            taken_y += 1
        yield x, y


def seed_cells(mask):
    paths = {
        "fault": [[(35, 103), (59, 92), (78, 88), (114, 71)]],
        "caldera": [[(87, 54), (70, 51), (51, 60), (41, 82), (43, 104),
                     (54, 120), (77, 128), (92, 122)]],
        "shoals": [[(51, 55), (57, 53), (54, 58), (51, 55)],
                   [(93, 85), (99, 85), (98, 90), (93, 85)],
                   [(57, 127), (64, 126), (61, 131), (57, 127)]]
    }
    cells = {p for path in paths[mask] for a, b in zip(path, path[1:]) for p in segment(a, b)}
    return sorted(cells, key=lambda p: (p[1], p[0]))


def grow(edition, mask, target, budget, step_cap=STEP_CAP, apron=16, record_launches=False):
    """Return a JSON-serializable record. Fate counts partition launch attempts."""
    seeds = seed_cells(mask)
    stride = WIDTH + 2 + 2 * apron
    rows = HEIGHT + 2 + 2 * apron
    offset = 1 + apron
    directions = (1, stride, -1, -stride)
    space = bytearray(rows * stride)
    # 1 = active empty cell, 2 = occupied cell, 3 = killing boundary/outer sentinel.
    for y in range(rows):
        for x in range(stride):
            if x <= 2 or x >= stride - 3 or y <= 2 or y >= rows - 3:
                space[x + y * stride] = 3
    parent = [-1] * len(space)
    def occupy(p):
        space[p] = 2
        for d in directions:
            n = p + d
            if space[n] == 0:
                ny, nx = divmod(n, stride)
                if 2 <= nx - offset < WIDTH - 2 and 2 <= ny - offset < HEIGHT - 2:
                    space[n] = 1
                    parent[n] = p
                else:
                    space[n] = 3
    for x, y in seeds:
        occupy(x + offset + (y + offset) * stride)
    xs, ys = zip(*seeds)
    xmin, xmax, ymin, ymax = min(xs), max(xs), min(ys), max(ys)
    rng = Random(edition)
    events = []
    launches = []
    fates = {"attached": 0, "escaped": 0, "timed_out": 0}
    steps = 0
    attempts = 0
    while len(events) < target and attempts < budget:
        attempts += 1
        # Uniform over perimeter cells, including each corner exactly once.
        left, right = max(1 - apron, xmin - 7), min(WIDTH - 2 + apron, xmax + 7)
        top, bottom = max(1 - apron, ymin - 7), min(HEIGHT - 2 + apron, ymax + 7)
        w, h = right - left, bottom - top
        t = rng.randrange(2 * (w + h))
        if t < w:
            x, y = left + t, top
        elif t < w + h:
            x, y = right, top + t - w
        elif t < 2 * w + h:
            x, y = right - (t - w - h), bottom
        else:
            x, y = left, bottom - (t - 2 * w - h)
        p = x + offset + (y + offset) * stride
        for walk in range(step_cap + 1):
            state = space[p]
            if state == 1:
                origin = parent[p]
                y, x = divmod(p, stride)
                py, px = divmod(origin, stride)
                x, y, px, py = x - offset, y - offset, px - offset, py - offset
                events.append([x, y, px, py])
                occupy(p)
                xmin, xmax = min(xmin, x), max(xmax, x)
                ymin, ymax = min(ymin, y), max(ymax, y)
                fate = 0
                fates["attached"] += 1
                break
            if state == 3:
                fate = 1
                fates["escaped"] += 1
                break
            if walk == step_cap:
                fate = 2
                fates["timed_out"] += 1
                break
            if state == 2:
                raise RuntimeError("launch intersects occupied region")
            p += directions[rng.getrandbits(2)]
        steps += walk
        if record_launches:
            terminal_y, terminal_x = divmod(p, stride)
            launches.append([fate, walk, terminal_x-offset, terminal_y-offset])
    result = {"format": "salt-negative/1", "edition": edition, "mask": mask,
            "size": [WIDTH, HEIGHT], "target": target, "budget": budget,
            "step_cap": step_cap, "attempts": attempts, "walk_steps": steps, "fates": fates,
            "status": "complete" if len(events) == target else "partial",
            "seeds": [list(p) for p in seeds], "events": events}
    if record_launches:
        result["launches"] = launches
    return result
