"""Compare cutoff policies and the binary64 ranking with 48-digit shell sums."""
from collections import Counter
import csv
from functools import cache
from itertools import product
from pathlib import Path
import sys

import mpmath as mp

mp.mp.dps = 48
rows = list(csv.DictReader(Path(sys.argv[1]).open()))
shells = Counter(x*x + y*y + z*z for x,y,z in product(range(-18,19), repeat=3))
shells.pop(0)

@cache
def part(bstr, radius, reciprocal):
    b = mp.mpf(bstr)
    hi = int(mp.mpf(radius)**2)
    if reciprocal:
        return 4/mp.pi * mp.fsum(n*mp.exp(-mp.pi**2*s/(4*b*b))/s for s,n in shells.items()
                                 if s<=hi and s%8==3)
    return mp.fsum((-1)**s*n*mp.erfc(b*mp.sqrt(s))/mp.sqrt(s) for s,n in shells.items() if s<=hi)

for row in rows:
    b, r, k = (row[x] for x in ('b','R','K'))
    row['hp'] = abs(part(b,r,False)-part(b,'18',False))+abs(part(b,k,True)-part(b,'18',True))
for cap in (100,300,1000):
    legal = [r for r in rows if int(r['cost'])<=cap]
    for desc,pool in [('all',legal),('equal R,K',[r for r in legal if r['R']==r['K']]),
                      ('fixed b',[r for r in legal if float(r['b'])==1])]:
        winner=min(pool,key=lambda r:(r['hp'],int(r['cost'])))
        print(cap,desc,*(winner[x] for x in ('b','R','K','cost')),mp.nstr(winner['hp'],10))
