"""Independent unit-move BFS. Exposes only lengths, with one scratch slot."""
from collections import deque


def shortest_lengths(width):
    if not 1 <= width <= 6:
        raise ValueError("packed search supports 1..6 real locations")
    base = width + 1
    places = [base ** i for i in range(base)]
    start = sum(i * p for i, p in enumerate(places))
    # Reserve 255 for unseen states; detect a distance overflow explicitly.
    unseen = 255
    distances = bytearray([unseen]) * (base ** base)
    distances[start] = 0
    queue = deque([start])
    goals = {}
    while queue:
        state = queue.popleft()
        symbols = tuple((state // p) % base for p in places)
        visible = symbols[:width]
        if width not in visible:
            goals.setdefault(visible, distances[state])
        # Source locations with equal symbols give identical successors.
        values = set(symbols)
        for place, old in zip(places, symbols):
            for new in values:
                if old == new:
                    continue
                successor = state + (new - old) * place
                if distances[successor] == unseen:
                    distance = distances[state] + 1
                    if distance >= unseen:
                        raise OverflowError("distance exceeded packed oracle representation")
                    distances[successor] = distance
                    queue.append(successor)
    if len(goals) != width ** width:
        raise RuntimeError("packed oracle failed to reach every target")
    return goals, len(distances) - distances.count(unseen)
