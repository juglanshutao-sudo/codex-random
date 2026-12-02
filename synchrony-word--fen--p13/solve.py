"""Diagnose synchronizability using pairs, then find the shortest reset word."""
from collections import defaultdict, deque
from itertools import combinations


def analyze_pairs(table, letter_count):
    """Compute each mergeable pair's distance to equality and any closed obstruction."""
    pairs = list(combinations(range(len(table)), 2))
    reverse = defaultdict(list)
    distance = {}
    for i, j in pairs:
        for k in range(letter_count):
            u, v = sorted((table[i][k], table[j][k]))
            if u == v:
                distance[i, j] = 1
            else:
                reverse[u, v].append((i, j))
    queue = deque(distance)
    while queue:
        pair = queue.popleft()
        for source in reverse.pop(pair, ()):
            if source not in distance:
                distance[source] = distance[pair] + 1
                queue.append(source)
    witness = next((pair for pair in pairs if pair not in distance), None)
    if witness is None:
        return distance, None
    orbit = {witness}
    queue.append(witness)
    while queue:
        i, j = queue.popleft()
        for k in range(letter_count):
            image = tuple(sorted((table[i][k], table[j][k])))
            if image not in orbit:
                orbit.add(image)
                queue.append(image)
    return distance, (witness, sorted(orbit))


def construct_witness(machine, table, distance):
    """Concatenate pair-merging paths until the current image is a singleton."""
    active = set(range(len(table)))
    word = []
    while len(active) > 1:
        selected = min(combinations(sorted(active), 2), key=distance.__getitem__)
        remaining = distance[selected]
        while remaining:
            left, right = selected
            for k, letter in enumerate(machine.alphabet):
                x, y = sorted((table[left][k], table[right][k]))
                next_distance = 0 if x == y else distance[x, y]
                if next_distance == remaining - 1:
                    word.append(letter)
                    active = {table[q][k] for q in active}
                    selected = (x, y)
                    remaining = next_distance
                    break
            else:
                raise AssertionError("no descending transition for mergeable pair")
    hardest = max(distance, key=distance.__getitem__)
    return {"word": word, "target": machine.states[next(iter(active))],
            "lower_bound_pair": [machine.states[i] for i in hardest],
            "pair_lower_bound": distance[hardest]}


def step(mask, column):
    image = 0
    while mask:
        low = mask & -mask
        image |= column[low.bit_length() - 1]
        mask ^= low
    return image


def result_path(machine, end, parent):
    path = []
    word = []
    mask = end
    while True:
        path.append([name for i, name in enumerate(machine.states) if mask & (1 << i)])
        if parent[mask] is None:
            break
        mask, letter = parent[mask]
        word.append(letter)
    return {"status": "shortest", "word": word[::-1], "length": len(word),
            "trace": path[::-1], "subsets_stored": len(parent)}


def solve(machine, max_subsets=100000, max_pair_work=1000000, fallback=False):
    if max_subsets < 1 or max_pair_work < 1:
        raise ValueError("both search budgets must be positive")
    n = len(machine.states)
    full = (1 << n) - 1
    parent = {full: None}
    if n == 1:
        return result_path(machine, full, parent)
    if not machine.alphabet:
        pair = list(machine.states[:2])
        return {"status": "impossible", "pair": pair, "orbit": [pair]}
    k = len(machine.alphabet)
    pair_work = (n * (n - 1) // 2) * (1 + k)
    if pair_work > max_pair_work:
        return {"status": "limited", "synchronizing": None, "stage": "pairs",
                "needed_pair_work": pair_work, "max_pair_work": max_pair_work}
    index = {label: i for i, label in enumerate(machine.states)}
    table = [[index[machine.transitions[q][a]] for a in machine.alphabet] for q in machine.states]
    distance, obstruction = analyze_pairs(table, k)
    if obstruction is not None:
        pair, orbit = obstruction
        return {"status": "impossible", "pair": [machine.states[i] for i in pair],
                "orbit": [[machine.states[i], machine.states[j]] for i, j in orbit]}

    if not fallback:
        del distance
    columns = [[1 << row[j] for row in table] for j in range(k)]
    queue = deque([full])
    while queue:
        mask = queue.popleft()
        for letter, column in zip(machine.alphabet, columns):
            image = step(mask, column)
            if image in parent:
                continue
            if len(parent) >= max_subsets:
                limited = {"status": "limited", "synchronizing": True, "stage": "subsets",
                           "subsets_stored": len(parent), "max_subsets": max_subsets}
                if fallback:
                    limited["reset_witness"] = construct_witness(machine, table, distance)
                return limited
            parent[image] = (mask, letter)
            if image.bit_count() == 1:
                return result_path(machine, image, parent)
            queue.append(image)
    raise AssertionError("pair decision and subset search disagree")
