"""V0: enumerate ordered search trees, simulate comparisons and observe a root switch."""
import itertools
import json


def shapes(lo, hi):
    if lo == hi:
        yield None
    for k in range(lo, hi):
        for left, right in itertools.product(shapes(lo, k), shapes(k + 1, hi)):
            yield (k, left, right)


def path(tree, position):
    count = 0
    while tree is not None:
        k, left, right = tree
        count += 1
        if position == 2 * k + 1:
            break
        tree = left if position < 2 * k + 1 else right
    return count


def trials():
    p = [1, 1, 1]
    out = []
    for q in ([0, 0, 0, 0], [10, 0, 0, 0]):
        weights = [w for pair in zip(q, p) for w in pair] + [q[-1]]
        rows = []
        for tree in shapes(0, len(p)):
            comparisons = [path(tree, target) for target in range(len(weights))]
            cost = sum(w * c for w, c in zip(weights, comparisons))
            rows.append(dict(tree=tree, comparisons=comparisons, cost=cost))
        best = min(rows, key=lambda row: row["cost"])
        out.append(dict(hit=p, gap=q, candidates=rows, best_root=best["tree"][0], cost=best["cost"]))
    assert [(r["best_root"], r["cost"]) for r in out] == [(1, 5), (0, 16)]
    return out


if __name__ == "__main__":
    print(json.dumps(trials(), indent=2))
