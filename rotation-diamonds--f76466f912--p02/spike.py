"""V0 direct enumeration of one four-by-four case and its intervention."""
import json
from itertools import permutations
from pathlib import Path

case = json.loads((Path(__file__).parent / "examples/diamond.json").read_text())
for intervention in ("base", "swap L0 positions 1,2"):
    if intervention != "base":
        case["left"][0][1:3] = reversed(case["left"][0][1:3])
    valid = []
    for matching in permutations(range(4)):
        blockers = []
        for i, row in enumerate(case["left"]):
            for j in row[:row.index(matching[i])]:
                if case["right"][j].index(i) < case["right"][j].index(matching.index(j)):
                    blockers.append((i, j))
        if not blockers:
            valid.append("".join(map(str, matching)))
        if matching == (1,0,3,2):
            print(intervention, matching, "blockers", blockers)
    print(intervention, "stable", valid)
