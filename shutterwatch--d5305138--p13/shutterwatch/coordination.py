"""Static-blueprint perimeter posts. No actors, lights or live door state enter here."""
from collections import deque
from functools import lru_cache
from .perception import DIRS, add, tile


@lru_cache(maxsize=512)
def perimeter_posts(terrain, anchor, reporter_origin, radius):
    """One outward-facing post per branch; narrow passages win within the band.

    Leave the reporter's approach to that investigator when another branch
    exists. A locked live door may prevent arrival; it never permits teleporting.
    """
    if not terrain or tile(terrain, anchor) in ('#', 'v'):
        return ()
    todo = deque([anchor])
    distance, branch, outward = {anchor: 0}, {anchor: None}, {}
    while todo:
        p = todo.popleft()
        for direction, delta in DIRS.items():
            q = add(p, delta)
            if q in distance or tile(terrain, q) in ('#', 'v'):
                continue
            distance[q] = distance[p]+1
            branch[q] = direction if p == anchor else branch[p]
            outward[q] = direction
            todo.append(q)
    choices = []
    for direction in DIRS:
        candidates = [p for p, steps in distance.items()
                      if branch[p] == direction and radius-1 <= steps <= radius]
        if not candidates:
            continue
        def preference(p):
            exits = [d for d in DIRS.values() if tile(terrain, add(p, d)) not in ('#', 'v')]
            through = len(exits) == 2 and (exits[0][0]+exits[1][0], exits[0][1]+exits[1][1]) == (0, 0)
            # A straight two-sided crossing blocks a route; a boundary corner
            # also has degree two but should not outrank that crossing.
            return not through, len(exits) != 2, abs(distance[p]-radius), p[1], p[0]
        post = min(candidates, key=preference)
        choices.append((direction, post, outward[post]))
    approach = branch.get(reporter_origin)
    alternatives = [choice for choice in choices if choice[0] != approach]
    if alternatives:
        choices = alternatives
    # A single responding partner covers a narrow crossing before an open floor
    # edge. Further static roster slots take the other branches in that order.
    choices.sort(key=lambda choice: preference(choice[1]))
    return tuple((post, facing) for _, post, facing in choices)
