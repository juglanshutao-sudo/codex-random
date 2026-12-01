"""Diagnose synchronizability using pairs, then find the shortest reset word."""
from collections import defaultdict, deque
from itertools import combinations


def pair_obstruction(table, letter_count):
    """Reverse-search pairs that can reach the diagonal, returning a closed obstruction."""
    pairs = list(combinations(range(len(table)), 2))
    reverse = defaultdict(list)
    mergeable = set()
    for i, j in pairs:
        for k in range(letter_count):
            u, v = sorted((table[i][k], table[j][k]))
            if u == v:
                mergeable.add((i, j))
            else:
                reverse[u, v].append((i, j))
    queue = deque(mergeable)
    while queue:
        for source in reverse.pop(queue.popleft(), ()):
            if source not in mergeable:
                mergeable.add(source)
                queue.append(source)
    witness = next((pair for pair in pairs if pair not in mergeable), None)
    if witness is None:
        return None
    orbit = {witness}
    queue.append(witness)
    while queue:
        i, j = queue.popleft()
        for k in range(letter_count):
            image = tuple(sorted((table[i][k], table[j][k])))
            if image not in orbit:
                orbit.add(image)
                queue.append(image)
    return witness, sorted(orbit)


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


def solve(machine, max_subsets=100000, max_pair_work=1000000):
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
    obstruction = pair_obstruction(table, k)
    if obstruction is not None:
        pair, orbit = obstruction
        return {"status": "impossible", "pair": [machine.states[i] for i in pair],
                "orbit": [[machine.states[i], machine.states[j]] for i, j in orbit]}

    columns = [[1 << row[j] for row in table] for j in range(k)]
    queue = deque([full])
    while queue:
        mask = queue.popleft()
        for letter, column in zip(machine.alphabet, columns):
            image = step(mask, column)
            if image in parent:
                continue
            if len(parent) >= max_subsets:
                return {"status": "limited", "synchronizing": True, "stage": "subsets",
                        "subsets_stored": len(parent), "max_subsets": max_subsets}
            parent[image] = (mask, letter)
            if image.bit_count() == 1:
                return result_path(machine, image, parent)
            queue.append(image)
    raise AssertionError("pair decision and subset search disagree")
