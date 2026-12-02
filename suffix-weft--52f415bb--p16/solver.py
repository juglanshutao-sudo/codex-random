"""Weighted dangling-suffix search. The empty suffix is the accepting node."""
from heapq import heappop, heappush
from itertools import combinations

from formats import header


class BudgetExceeded(ValueError):
    pass


def solve(table, limit=None):
    if limit is not None and (type(limit) is not int or limit < 0):
        raise ValueError("比较预算必须是非负整数")
    attempts = 0
    edges = 0

    def counted():
        nonlocal attempts
        if limit is not None and attempts >= limit:
            raise BudgetExceeded(f"未定：已用完 {attempts} 次比较。增大 --limit 后重试。")
        attempts += 1

    def stats():
        return {"comparisons": attempts, "compatible_edges": edges,
                "discovered_residuals": len(distances.keys() - {""})}

    distances = {}
    parents = {}
    queue = []

    def relax(state, cost, previous, action):
        nonlocal edges
        edges += 1
        if state not in distances or cost < distances[state]:
            distances[state] = cost
            parents[state] = previous, action
            heappush(queue, (cost, state))

    for name, word in table.items():
        if word == "":
            proof = header(table, "ambiguous")
            proof.update(stream="", parses=[[], [name]], lower_than_witness={})
            return proof, stats()

    for (left, a), (right, b) in combinations(table.items(), 2):
        counted()
        if len(a) > len(b):
            left, right, a, b = right, left, b, a
        if b.startswith(a):
            relax(b[len(a):], len(b), None, (left, right))

    while queue:
        cost, residual = heappop(queue)
        if distances[residual] != cost:
            continue
        if residual == "":
            break
        for name, word in table.items():
            counted()
            if residual.startswith(word):
                relax(residual[len(word):], cost, residual, (name, False))
            elif word.startswith(residual):
                added = len(word) - len(residual)
                relax(word[len(residual):], cost + added, residual, (name, True))

    if "" not in distances:
        proof = header(table, "unique")
        proof["closed_residuals"] = sorted(distances)
        return proof, stats()

    state = ""
    changes = []
    while True:
        previous, action = parents[state]
        if previous is None:
            left, right = action
            break
        changes.append(action)
        state = previous
    parses = [[left], [right]]
    shorter = 0
    for name, swapped in reversed(changes):
        parses[shorter].append(name)
        if swapped:
            shorter = 1 - shorter
    stream = "".join(table[name] for name in parses[0])
    proof = header(table, "ambiguous")
    # Distances capped at witness length: omitted labels have that default value.
    proof.update(stream=stream, parses=parses,
                 lower_than_witness={key: cost for key, cost in sorted(distances.items())
                                     if cost < len(stream)})
    return proof, stats()
