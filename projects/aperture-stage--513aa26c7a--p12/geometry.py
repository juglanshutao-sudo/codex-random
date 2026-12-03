"""All coordinates are millimetres. The front sheet is the z=0 plane."""
from collections import deque


def project_edge(edge, eye, distance, depth):
    """Front-plane coordinate of a ray through an edge in the target plane."""
    return eye + (edge - eye) * distance / (distance + depth)


def loose_parts(rows):
    """Find material components without a four-neighbour path to the perimeter."""
    h, w = len(rows), len(rows[0])
    unseen = {(x, y) for y, row in enumerate(rows) for x, cell in enumerate(row) if cell == '#'}
    loose = []
    while unseen:
        start = min(unseen, key=lambda cell: (cell[1], cell[0]))
        unseen.remove(start)
        queue = deque([start])
        part = []
        anchored = False
        while queue:
            x, y = queue.popleft()
            part.append((x, y))
            anchored |= x in (0, w-1) or y in (0, h-1)
            for p in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
                if p in unseen:
                    unseen.remove(p)
                    queue.append(p)
        if not anchored:
            loose.append(sorted(part))
    return loose
