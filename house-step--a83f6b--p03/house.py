"""Exact integer apportionment rules; group order breaks ties."""
def hamilton(weights, seats):
    total = sum(weights)
    quotas = [divmod(seats * w, total) for w in weights]
    base = [q for q, r in quotas]
    residues = tuple(r for q, r in quotas)
    left = seats - sum(base)
    rank = sorted(range(len(weights)), key=lambda i: (-residues[i], i))
    for i in rank[:left]:
        base[i] += 1
    if left and residues[rank[left-1]] == residues[rank[left]]:
        tie = "cutoff"
    elif len(set(residues)) < len(weights):
        tie = "other"
    else:
        tie = "strict"
    return tuple(base), residues, tie


def webster_path(weights, seats):
    current = [0] * len(weights)
    history = [tuple(current)]
    for _ in range(seats):
        winner = 0
        for i in range(1, len(weights)):
            if weights[i] * (2 * current[winner] + 1) > weights[winner] * (2 * current[i] + 1):
                winner = i
        current[winner] += 1
        history.append(tuple(current))
    return history
