"""Run the V0 comparisons independently against raw-profile total rankings."""

import itertools
import json
import random
from collections import Counter

from oracle import accepts, first_order
from ranking import Candidate, compare, contradiction, demote


def check(width, profiles, stats):
    groups = {str(i): [Candidate(2*i+2, "target", tuple(w), True),
                       Candidate(2*i+3, "rival", tuple(r), False)]
              for i, (w, r) in enumerate(profiles)}
    rows = compare(groups)
    stages, pending = demote(width, rows)
    assert (first_order(width, profiles) is None) == bool(pending)
    stats["systems"] += 1
    if pending:
        core, repairs = contradiction(width, pending)
        subset = [(r.winner.counts, r.rival.counts) for r in core]
        assert first_order(width, subset) is None
        for i, order in enumerate(repairs):
            trial = subset[:i] + subset[i+1:]
            assert first_order(width, trial) is not None and accepts(order, trial)
            stats["core_drop_witnesses"] += 1
        stats["unsatisfiable"] += 1
    else:
        for choice in itertools.product(*(itertools.permutations(layer) for layer, _ in stages)):
            assert accepts(tuple(itertools.chain.from_iterable(choice)), profiles)
            stats["layer_refinements"] += 1
        stats["satisfiable"] += 1


def main():
    stats = Counter()
    signs = list(itertools.product([-1, 0, 1], repeat=3))
    for n in (1, 2):
        for system in itertools.combinations_with_replacement(signs, n):
            profiles = [(tuple(max(v, 0) for v in row), tuple(max(-v, 0) for v in row))
                        for row in system]
            check(3, profiles, stats)
    exhaustive = dict(stats)
    rng = random.Random(902)
    for width in range(1, 8):
        for _ in range(30):
            profiles = [(tuple(rng.randrange(5) for _ in range(width)),
                         tuple(rng.randrange(5) for _ in range(width)))
                        for _ in range(rng.randint(1, 8))]
            check(width, profiles, stats)
    print(json.dumps({"three_constraint_exhaustive": exhaustive, "all": dict(stats),
                      "seed": 902, "random_systems_per_width": 30}, indent=2))


if __name__ == "__main__":
    main()
