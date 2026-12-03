"""Independent exhaustive partial three-bit ternary tables and a four-bit witness."""
import json
from functools import cache
from fractions import Fraction as F
from itertools import product
from pathlib import Path

def lifetime(labels, policy):
    @cache
    def E(s):
        requests=set(range(3))-{labels[s]}
        total=F()
        for m in requests:
            targets=[t for t,label in enumerate(labels) if label==m and (t & s)==s]
            if not targets:
                continue
            if policy!='full':
                cost=min((t^s).bit_count() for t in targets)
                targets=[t for t in targets if (s^t).bit_count()==cost]
            if policy=='lex': targets=targets[:1]
            total+=1+max(E(t) for t in targets)
        return total/len(requests)
    return E(0)

# Include undefined codewords, allowing the erased page to be undefined too.
total=ties=extra=official_total=official_ties=0
for blank,tail in product((0,None),product(range(-1,3),repeat=7)):
    labels=(blank,)+tuple(None if v<0 else v for v in tail)
    if not set(range(3)).issubset(labels): continue
    a,b,c=[lifetime(labels,p) for p in ('lex','cheap','full')]
    total+=1; ties+=a<b; extra+=b<c
    if None not in labels:
        official_total+=1; official_ties+=a<b
assert (official_total,official_ties,extra)==(1932,192,0)
book=json.loads(Path('examples/extra4.json').read_text())['decode']
values=[lifetime(tuple(book),p) for p in ('lex','cheap','full')]
assert values==[F(29,16),F(29,16),F(35,16)]
print('ternary three-bit tables with blank decoded as 0 or unassigned, missing entries allowed',total)
print('gain through ties',ties,'strict extra-flip gain',extra)
print('restriction to fully assigned and blank 0',official_total,'tie losses',official_ties)
print('extra4 checked',*[str(v) for v in values])
