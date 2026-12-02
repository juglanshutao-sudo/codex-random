"""V0: directly enumerate small schedules, preserving both cost and height."""
from itertools import combinations


def outcomes(nodes, fanin):
    if len(nodes) == 1:
        return {(0, nodes[0][1])}
    result = set()
    for width in range(2, min(len(nodes), fanin) + 1):
        for group in combinations(range(len(nodes)), width):
            weight = sum(nodes[i][0] for i in group)
            height = max(nodes[i][1] for i in group) + 1
            rest = [node for i, node in enumerate(nodes) if i not in group]
            for cost, depth in outcomes(rest + [(weight, height)], fanin):
                result.add((weight + cost, depth))
    return result


if __name__ == "__main__":
    for weights, k in [([1, 1, 2, 5], 2), ([1, 1, 1, 1], 3)]:
        pairs = outcomes([(x, 0) for x in weights], k)
        print(weights, "fan-in", k, "attainable (written, height)", sorted(pairs))
