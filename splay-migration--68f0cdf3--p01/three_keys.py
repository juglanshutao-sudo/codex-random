"""Independent three-key oracle from the three reachable tree shapes."""
from itertools import pairwise
import json


def oracle(trace):
    # Root 0 or 2 gives a monotone chain, root 1 gives the balanced tree.
    distance = sum(abs(a - b) for a, b in pairwise((1, *trace)))
    fixed = sum(1 if key == 1 else 2 for key in trace)
    return fixed, len(trace) + distance, distance


if __name__ == "__main__":
    for mode, trace in [("grouped", [0]*4 + [1]*4 + [2]*4), ("scan", [0, 1, 2]*4)]:
        static, comparisons, rotations = oracle(trace)
        print(json.dumps(dict(mode=mode, trace=trace, fixed=static,
                              comparisons=comparisons, rotations=rotations,
                              unit_cost=comparisons + rotations)))
