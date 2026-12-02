"""Independent V0: orbit closure by moving a printed patch one generator at a time."""
from collections import deque
from itertools import product


def orbit(rows):
    seen = {rows}
    fringe = deque([rows])
    while fringe:
        tile = fringe.popleft()
        neighbors = [tile[1:] + tile[:1],
                     tuple(row[1:] + row[:1] for row in tile),
                     tile[::-1], tuple(row[::-1] for row in tile)]
        if len(tile) == len(tile[0]):
            neighbors.append(tuple("".join(col) for col in zip(*tile)))
        for candidate in neighbors:
            if candidate not in seen:
                seen.add(candidate)
                fringe.append(candidate)
    return seen


if __name__ == "__main__":
    for h, w in ((1, 1), (1, 4), (2, 3), (3, 3)):
        classes = set()
        for bits in product("AB", repeat=w*h):
            tile = tuple("".join(bits[i:i+w]) for i in range(0, w*h, w))
            classes.add(min(orbit(tile)))
        print(f"{w}x{h} binary: {2**(w*h)} tiles, {len(classes)} orbits")
