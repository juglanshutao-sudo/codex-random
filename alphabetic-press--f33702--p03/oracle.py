"""Independent bounded oracle: enumerate preorder shapes by leaf/internal decisions."""
from functools import lru_cache
from itertools import product
from math import comb
from prefix import codes_for, weighted_cost


@lru_cache(None)
def depth_vectors(n):
    # Pending depths, not split intervals or memoized interval optima.
    shapes = []

    def walk(pending, depths, remaining_forks):
        if not pending:
            if not remaining_forks:
                shapes.append(tuple(depths))
            return
        depth, *tail = pending
        walk(tail, [*depths, depth], remaining_forks)
        if remaining_forks:
            walk([depth + 1, depth + 1, *tail], depths, remaining_forks - 1)

    walk([0], [], n - 1)
    assert len(shapes) == comb(2*n-2, n-1) // n
    return tuple(shapes)


def exhaustive():
    count = 0
    for n in range(1, 7):
        shapes = depth_vectors(n)
        for weights in product(range(1, 4), repeat=n):
            observed = weighted_cost(weights, codes_for(weights, "optimal"))
            exact = min(sum(w*d for w, d in zip(weights, depths)) for depths in shapes)
            if observed != exact:
                raise AssertionError((weights, observed, exact))
            count += 1
    return count


if __name__ == "__main__":
    print(f"{exhaustive()} positive weight vectors checked against all ordered shapes through n=6")
