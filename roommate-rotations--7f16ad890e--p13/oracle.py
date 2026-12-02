"""Check pairings directly against the original profile, without Irving's algorithm."""
from itertools import combinations


def blocking_pairs(profile, pairs):
    partners = {}
    if not isinstance(pairs, (list, tuple)):
        raise ValueError("配对必须为数组")
    for pair in pairs:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError("每一对须含两人")
        left, right = pair
        if any(not isinstance(p, str) or p not in profile or p in partners for p in pair) or left == right:
            raise ValueError("配对有重复、未知成员或自配")
        partners[left], partners[right] = right, left
    if set(partners) != set(profile):
        raise ValueError("配对未覆盖所有成员")
    rank = {p: {q: i + 1 for i, q in enumerate(row)} for p, row in profile.items()}
    result = []
    for a, b in combinations(sorted(profile), 2):
        if rank[a][b] < rank[a][partners[a]] and rank[b][a] < rank[b][partners[b]]:
            result.append({
                "pair": [a, b], "current": [partners[a], partners[b]],
                "preferred_ranks": [rank[a][b], rank[b][a]],
                "current_ranks": [rank[a][partners[a]], rank[b][partners[b]]],
            })
    return result


def perfect_pairings(people):
    if not people:
        yield []
        return
    first, *others = people
    for i, second in enumerate(others):
        for tail in perfect_pairings(others[:i] + others[i + 1:]):
            yield [[first, second], *tail]


def enumerate_stable(profile):
    if len(profile) > 10:
        raise ValueError("穷举支持至多 10 人")
    count, stable = 0, []
    for pairs in perfect_pairings(sorted(profile)):
        count += 1
        if not blocking_pairs(profile, pairs):
            stable.append(pairs)
    return {"examined": count, "solutions": stable}
