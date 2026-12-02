"""Independent flat-leaf enumeration for the interactive citation comparisons."""
import itertools
import json
import math
from pathlib import Path
import re
import subprocess

root = Path(__file__).resolve().parents[1]
cases = json.loads(subprocess.check_output(
    ["node", "-p", "JSON.stringify(require('./cases.js'))"], cwd=root, text=True
))

for case in cases:
    leaves = [leaf for sheet in case["sheets"] for leaf in sheet["leaves"]]
    size = len(leaves)
    # Start with freely permuted leaves, then discard broken conjugate pairs.
    orders = [order for order in itertools.permutations(range(size))
              if all((order[i] ^ 1) == order[-i-1] for i in range(size//2))]

    def follows(observation, order):
        number = order.index(observation["leaf"])
        printed = leaves[observation["leaf"]]
        if observation["kind"] == "signature":
            numeral = printed["signature"].split()[-1]
            return number+1 == {"i": 1, "ii": 2, "iii": 3}[numeral]
        if observation["kind"] == "catchword":
            if number+1 == size:
                return False
            opening = re.match(r"\w+", leaves[order[number+1]]["recto"]).group()
            return opening == printed["catchword"]
        return number < order.index(observation["later"])

    print(case["id"], math.factorial(size), "permutations", len(orders), "conjugate bindings")
    for i, j in itertools.combinations(range(len(case["clues"])), 2):
        pair = [case["clues"][i], case["clues"][j]]
        if sum(rule["kind"] == "text" for rule in pair) != 1:
            continue
        counts = [sum(all(follows(rule, order) for rule in pair) and follows(w["claim"], order)
                      for order in orders) for w in case["witnesses"]]
        print((i, j), counts)
