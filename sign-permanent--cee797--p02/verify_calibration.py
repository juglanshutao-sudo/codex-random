"""Independent K4,4 audit: raw sign enumeration and multinomial counts, no elimination."""
import csv
import itertools
import json
from collections import Counter
from decimal import Decimal, localcontext
from fractions import Fraction
from math import comb
from pathlib import Path

out = Path('evidence/v3/k44')
terms = []
for p in itertools.permutations(range(4)):
    mask = sum(1 << (4 * i + j) for i, j in enumerate(p))
    parity = sum(a > b for a, b in itertools.combinations(p, 2)) % 2
    terms.append((mask, parity))
signs = Counter()
for flips in range(1 << 16):
    det = sum((-1) ** ((mask & flips).bit_count() + parity) for mask, parity in terms)
    signs[det ** 2] += 1
assert len(signs) == 3
manifest = json.loads((out / 'cases.json').read_text())
compressed = manifest['cases']['custom']['gauge_distribution']
assert all(Fraction(signs[x], 65536) == Fraction(compressed[str(x)], sum(compressed.values()))
           for x in signs)
print('完整 4×4 边签名计数', sorted(signs.items()))
with (out / 'calibration.csv').open() as f, localcontext() as ctx:
    ctx.prec = 24
    for row in csv.DictReader(f):
        b = int(row['budget'])
        totals = Counter()
        (a, wa), (c, wc), (d, wd) = sorted(signs.items())
        for i in range(b + 1):
            for j in range(b - i + 1):
                k = b - i - j
                totals[a*i+c*j+d*k] += comb(b, i) * comb(b-i, j) * wa**i * wc**j * wd**k
        norm = sum(totals.values())
        target = 24*b
        sq = {v: Fraction((v-target)**2, target**2) for v in totals}
        mu = sum(totals[v]*sq[v] for v in totals) / norm
        variance = sum(totals[v]*(sq[v]-mu)**2 for v in totals) / norm
        se2 = variance / int(row['repeats'])
        outside = Fraction(sum(w for v,w in totals.items() if abs(v-target)*4>target), norm)
        assert Decimal(row['theory_mse_se']) == (Decimal(se2.numerator)/Decimal(se2.denominator)).sqrt()
        assert Decimal(row['theory_tail']) == Decimal(outside.numerator)/Decimal(outside.denominator)
        print(f'B={b}  超限概率={outside}  MSE标准误平方={se2}')
