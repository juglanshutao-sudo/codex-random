"""Shortest ladder counts and up to two deterministic witnesses."""
from collections import defaultdict, deque


def patterns(word):
    for index in range(len(word)):
        yield word[:index] + "_" + word[index + 1:]


def solve(words, start, end, blocked=()):
    allowed = sorted({w for w in words if len(w) == len(start)} - set(blocked))
    if start == end or start not in allowed or end not in allowed:
        raise ValueError("choose distinct, equal-length, unblocked dictionary endpoints")
    buckets = defaultdict(list)
    for word in allowed:
        for key in patterns(word):
            buckets[key].append(word)

    queue = deque([start])
    distance = {start: 0}
    count = {start: 1}
    parents = defaultdict(list)
    while queue:
        word = queue.popleft()
        level = distance[word] + 1
        if end in distance and level > distance[end]:
            break
        for key in patterns(word):
            for other in buckets[key]:
                if other not in distance:
                    distance[other] = level
                    count[other] = 0
                    queue.append(other)
                if distance[other] == level:
                    count[other] += count[word]
                    parents[other].append(word)

    def witness(rank):
        route = [end]
        while route[-1] != start:
            # Paths reaching this vertex partition by their immediate parent.
            for parent in parents[route[-1]]:
                if rank < count[parent]:
                    route.append(parent)
                    break
                rank -= count[parent]
        return route[::-1]

    total = count.get(end, 0)
    return {"status": "unreachable" if total == 0 else "unique" if total == 1 else "ambiguous",
            "steps": distance.get(end), "count": total,
            "witnesses": [witness(n) for n in range(min(total, 2))]}
