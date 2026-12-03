"""From the P02 project root: python -B reviews/repro-v1-data/independent.py MATRIX BOUNDARY."""
import csv
import sys
from decimal import Decimal as D, getcontext
from pathlib import Path

getcontext().prec = 54

def data(path):
    with path.open() as source:
        return list(csv.DictReader(source))

def mechanics(h, x):
    half = D('.5')
    rest = (half**2 + h**2).sqrt()
    y = h*(1-x)
    length = (half**2 + y**2).sqrt()
    return 2*(rest-length)*y/(rest*length*(2*h)**3)

def folds(h):
    r = 2*h
    distance = ((1+r*r)**(D(1)/3)-1).sqrt()/r
    return 1-distance, 1+distance

matrix, boundary = map(Path, sys.argv[1:])
for folder in sorted(matrix.iterdir()):
    h = D(folder.name.split('-')[1])
    peak, trough = folds(h)
    rootrows = data(folder/'roots.csv')
    for factor,count in [('0.95',3),('1.0',2),('1.05',1)]:
        roots = [D(q['x']) for q in rootrows if q['factor']==factor]
        assert len(set(roots))==count
        assert max(abs(mechanics(h,x)-D(factor)*mechanics(h,peak)) for x in roots)<D('1e-11')
    tracks = data(folder/'continuation.csv')
    for step in ['0.025','0.07','0.14']:
        rows = [q for q in tracks if q['ds']==step]
        xx = [D(q['x']) for q in rows]
        assert all(b>a for a,b in zip(xx,xx[1:])) and xx[-1]>=D('2.2')
        assert all(sum(a<f<=b for a,b in zip(xx,xx[1:]))==1 for f in (peak,trough))
        err=max(abs(mechanics(h,D(q['x']))-D(q['p'])) for q in rows)
        assert err<D('1e-11')
        print('height',h,'ds',step,'root counts 3/2/1; fold crossings 1/1; max force error',f'{err:.4e}')
h = D('.075')
peak, trough = folds(h)
last = data(boundary/'load_steps.csv')[-1]
p, x = D(last['p']), D(last['x'])
lo, hi = trough, D(3)
for _ in range(140):
    mid = (lo+hi)/2
    if mechanics(h,mid)<p: lo=mid
    else: hi=mid
print('boundary CSV',last)
print('target minus independently computed peak',p-mechanics(h,peak))
print('independent unique inverted root', (lo+hi)/2)
print('distance from reported root',abs(x-(lo+hi)/2))
assert p>mechanics(h,peak) and x<trough and last['status']=='converged'
