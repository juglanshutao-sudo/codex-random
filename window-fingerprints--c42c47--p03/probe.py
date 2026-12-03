"""Exhaustive finite checks and two explicit witnesses. No external modules."""
from collections import Counter
from itertools import product
import json

from fingerprint import aligned, index, match, winners


def run():
    oracle = 0
    for n in range(8):
        for values in product(range(3), repeat=n):
            for w in range(1, 6):
                expected = [min(range(i,i+w), key=lambda j:(values[j],-j))
                            for i in range(n-w+1)]
                assert list(winners(values, w)) == expected
                oracle += 1

    documents = list(product(("ash", "ink"), repeat=6))
    results = []
    witness = None
    for k,w in ((1,1),(1,3),(2,2),(2,3),(3,2)):
        t = k+w-1
        indices = {s:index(s,k,w) for s in documents}
        counts = Counter()
        for x,a in indices.items():
            for y,b in indices.items():
                for length in range(t,7):
                    for i in range(7-length):
                        for j in range(7-length):
                            if x[i:i+length] == y[j:j+length]:
                                assert aligned(a,b,i,j,length,k)
                                counts[length] += 1
                if witness is None and (k,w)==(2,3):
                    length=t-1
                    for i in range(1,6-length):
                        for j in range(1,6-length):
                            if (x[i:i+length] == y[j:j+length] and x[i-1]!=y[j-1]
                                    and x[i+length]!=y[j+length] and not aligned(a,b,i,j,length,k)):
                                witness = dict(k=k,w=w,left=x,right=y,start_left=i,start_right=j,
                                               length=length,left_selected=a.selected,right_selected=b.selected,
                                               left_windows=a.windows,right_windows=b.windows)
        results.append(dict(k=k,w=w,by_length=dict(sorted(counts.items()))))
    assert witness
    x=index(("ash","ink","rain","tide","door"),1,1,1)
    y=index(("oil","leaf","pond","hill","sun"),1,1,1)
    false=match(x,y,2)
    assert false["candidates"] > 0 and false["verified"] == 0
    return {"oracle_comparisons":oracle, "six_token_binary_documents":len(documents),
            "aligned_intervals":results,"short_witness":witness,"one_bit_collision":false}


if __name__ == "__main__":
    print(json.dumps(run(),indent=2))
