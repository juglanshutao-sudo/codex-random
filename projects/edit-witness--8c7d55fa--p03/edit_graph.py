"""Independent exact oracle on the graph of unit-cost literal string edits."""

from collections import Counter, deque


class SearchLimit(ValueError):
    """The requested graph-search resource budget was exhausted."""


def neighbors(word, alphabet):
    """Return unique states reachable with exactly one edit in stable order."""
    adjacent = set()
    for index, char in enumerate(word):
        prefix, suffix = word[:index], word[index + 1:]
        adjacent.add(prefix + suffix)
        for new in alphabet:
            if new != char:
                adjacent.add(prefix + new + suffix)
        if suffix and char != suffix[0]:
            adjacent.add(prefix + suffix[0] + char + suffix[1:])
    for index in range(len(word) + 1):
        for new in alphabet:
            adjacent.add(word[:index] + new + word[index:])
    return sorted(adjacent)


def all_goal_distances(source, goals, alphabet):
    """Ordinary BFS, including intermediate nodes outside the target vocabulary."""
    pending = set(goals)
    if any(not set(word).issubset(alphabet) for word in pending):
        raise ValueError("target contains characters outside the search alphabet")
    distances = {source: 0}
    frontier = deque([source])
    pending.discard(source)
    while pending and frontier:
        word = frontier.popleft()
        for next_word in neighbors(word, alphabet):
            if next_word in distances:
                continue
            distances[next_word] = distances[word] + 1
            pending.discard(next_word)
            frontier.append(next_word)
    if pending:
        raise ValueError("alphabet does not connect all targets")
    return {target: distances[target] for target in goals}


def shortest_script(source, target, max_states=250_000):
    """Return a shortest path using bounded BFS with a safe multiset lower bound.

    Every threshold has a fresh visited table. A state first reached at the
    smallest depth has at least as many remaining moves as a later visit.
    The budget counts accepted states across all thresholds for this pair.
    """
    if max_states < 1:
        raise ValueError("max_states must be positive")
    if source == target:
        return [source]
    alphabet = sorted(set(source + target))
    target_counts = Counter(target)

    def moves_needed(word):
        counts = Counter(word)
        deficit = sum(max(0, k - counts[ch]) for ch, k in target_counts.items())
        surplus = len(word) - len(target) + deficit
        return max(deficit, surplus)

    accepted = 0
    for bound in range(moves_needed(source), max(len(source), len(target)) + 1):
        parent = {source: None}
        frontier = deque([(source, 0)])
        accepted += 1
        if accepted > max_states:
            raise SearchLimit(f"oracle exceeded {max_states} admitted states")
        while frontier:
            word, depth = frontier.popleft()
            if depth == bound:
                continue
            for next_word in neighbors(word, alphabet):
                if next_word in parent or depth + 1 + moves_needed(next_word) > bound:
                    continue
                accepted += 1
                if accepted > max_states:
                    raise SearchLimit(f"oracle exceeded {max_states} admitted states")
                parent[next_word] = word
                if next_word == target:
                    path = [target]
                    while path[-1] != source:
                        path.append(parent[path[-1]])
                    return path[::-1]
                frontier.append((next_word, depth + 1))
    raise AssertionError("direct substitution/insertion/deletion path was lost")
