"""V0: independent exponent-bucket experiment, no production imports."""
from collections import defaultdict


def probe(a, b, side, reverse=False):
    bins = defaultdict(list)
    for i in range(a.bit_length()):
        for j in range(b.bit_length()):
            if (a >> i) & (b >> j) & 1:
                bins[i+j].append(f'{i}.{j}')
    initial = sorted(t for group in bins.values() for t in group)
    for k in range(2 * side - 2):
        while len(bins[k]) >= 2:
            p, q = (bins[k].pop(-1 if reverse else 0) for _ in range(2))
            bins[k+1].append(f'{p}|{q}')
    value = sum(len(ids) << k for k, ids in bins.items())
    assert value == a*b
    assert sorted(t for ids in bins.values() for ident in ids for t in ident.split('|')) == initial
    print(f'{a} × {b} | side={side} reverse={reverse} | {value}', {k:v for k,v in sorted(bins.items()) if v})
    return bins


if __name__ == '__main__':
    x, y = probe(19,13,5), probe(19,13,5,True)
    assert set(x[5][0].split('|')) != set(y[5][0].split('|'))
    probe(1206,604,11)
    assert len(probe(3,3,2)[2]) == 2
