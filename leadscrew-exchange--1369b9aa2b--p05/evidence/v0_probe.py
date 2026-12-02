"""V0 independent model: enumerate physical pieces, then erase identities."""
from collections import defaultdict
from fractions import Fraction as F
from itertools import permutations
import json


def physical_trains(pieces, count):
    configurations = defaultdict(set)
    for slots in permutations(range(len(pieces)), count):
        values = tuple(pieces[s] for s in slots)
        pairs = tuple(sorted(zip(values[::2], values[1::2])))
        ratio = F(1)
        for driver, driven in pairs:
            ratio *= F(driver, driven)
        configurations[ratio].add(pairs)
    return configurations


if __name__ == '__main__':
    grizzly = physical_trains([40, 65, 60, 30], 4)
    target = F(16, 13)
    one = physical_trains([20, 40, 60], 4)
    two = physical_trains([20, 40, 40, 60], 4)
    assert ((40, 65), (60, 30)) in grizzly[target]
    assert not one and two[F(3, 4)]
    assert F(127, 40) * F(40, 127) == 1
    print(json.dumps({
        "method": "enumerate unique physical tokens by permutation",
        "grizzly_13_TPI_compound_witnesses": sorted(grizzly[target]),
        "three_physical_pieces_compound_ratio_count": len(one),
        "four_physical_pieces_ratio_count": len(two),
        "8_TPI_times_40_over_127_mm": "1"
    }, indent=2))
