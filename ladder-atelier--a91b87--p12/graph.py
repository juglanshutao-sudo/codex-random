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


def suggest_single_block(words, start, end, blocked=(), max_checks=200):
    """List every one-word deletion that leaves a unique shortest route."""
    if max_checks < 0:
        raise ValueError("--max-checks must be nonnegative")
    original = solve(words, start, end, blocked)
    result = {"original": original, "status": None, "minimum_blocks": None,
              "checked": 0, "fixes": []}
    if original["count"] == 0:
        result["status"] = "unreachable"
        return result
    if original["count"] == 1:
        result.update(status="already_unique", minimum_blocks=0)
        return result

    # A deletion outside both witnesses leaves both original shortest routes.
    candidates = sorted({word for path in original["witnesses"] for word in path[1:-1]})
    if len(candidates) > max_checks:
        raise ValueError(f"need {len(candidates)} candidate checks; "
                         f"rerun with --max-checks {len(candidates)} or higher")
    existing = set(blocked)
    for word in candidates:
        after = solve(words, start, end, existing | {word})
        if after["count"] == 1:
            result["fixes"].append({"block": word, "steps": after["steps"],
                                    "witness": after["witnesses"][0]})
    result["checked"] = len(candidates)
    result["fixes"].sort(key=lambda fix: (fix["steps"], fix["block"]))
    if result["fixes"]:
        result.update(status="single_block_available", minimum_blocks=1)
    else:
        result["status"] = "no_single_block"
    return result
