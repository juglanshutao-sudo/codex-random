"""Minimum path cover of timed calls. Each simultaneous duty has its own vertex."""
from collections import deque
from math import inf


def shortest_walks(places, links):
    distances = {(a, b): 0 if a == b else inf for a in places for b in places}
    paths = {(a, a): [a] for a in places}
    for a, b, seconds in links:
        if seconds < distances[a, b]:
            distances[a, b], paths[a, b] = seconds, [a, b]
    for mid in places:
        for a in places:
            for b in places:
                via = distances[a, mid] + distances[mid, b]
                if via < distances[a, b]:
                    distances[a, b] = via
                    paths[a, b] = paths[a, mid] + paths[mid, b][1:]
    return distances, paths


def minimum_tracks(slots, distance):
    """Slots are in start-time order. Reachability is transitive by triangle inequality."""
    size = len(slots)
    edges = [[j for j in range(i + 1, size)
              if a['end'] + distance[a['to'], slots[j]['from']] <= slots[j]['start']]
             for i, a in enumerate(slots)]
    left, right = {}, {}
    for source in range(size):
        parents = {}
        queue = deque([source])
        end = None
        while queue and end is None:
            i = queue.popleft()
            for j in edges[i]:
                if j in parents:
                    continue
                parents[j] = i
                if j not in right:
                    end = j
                    break
                queue.append(right[j])
        while end is not None:
            i = parents[end]
            previous = left.get(i)
            left[i], right[end] = end, i
            end = previous

    tracks = []
    for first in range(size):
        if first not in right:
            chain = [first]
            while chain[-1] in left:
                chain.append(left[chain[-1]])
            tracks.append(chain)

    # Alternating reachability yields a minimum vertex cover and its dual antichain.
    seen_l = set(range(size)) - left.keys()
    seen_r = set()
    queue = deque(sorted(seen_l))
    while queue:
        i = queue.popleft()
        for j in edges[i]:
            if j != left.get(i) and j not in seen_r:
                seen_r.add(j)
                if j in right and right[j] not in seen_l:
                    seen_l.add(right[j])
                    queue.append(right[j])
    return tracks, sorted(seen_l - seen_r)
