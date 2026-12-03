"""Four distinct paper-strip labels. Independent permutation oracle for V0."""
from itertools import chain
import json

def trace(word, skip):
    order = "ABCD"
    rows = [order]
    for n, op in enumerate(word, 1):
        if n != skip:
            indices = (0, 2, 1, 3) if op == 'C' else (1, 0, 3, 2)
            order = ''.join(order[i] for i in indices)
        rows.append(order)
    return rows

samples = {
    word: {str(skip): trace(word, skip) for skip in range(len(word)+1)}
    for word in ("CTC", "CTCTC")
}
assert [v[-1] for v in samples["CTC"].values()] == ["CDAB","BDAC","ABCD","CADB"]
tails = {k:v for k,v in samples["CTCTC"].items() if v[-1]=="DCBA"}
assert list(tails)==["1","5"]
assert [k for k,v in tails.items() if v[1][1]=="B"]==["1"]
print(json.dumps(samples, indent=2))
