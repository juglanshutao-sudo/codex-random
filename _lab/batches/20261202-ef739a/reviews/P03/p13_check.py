"""A fixed root and a mobile root cross at the midpoint of a perturbation path."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from rootlab import Q, compare
r = compare([Q(0), Q(1)], [Q(0), Q(2)])
assert r['status'] == 'rank_paired'
assert [x['lo'] for x in r['intervals']] == ['-1','0']
assert [x['hi'] for x in r['intervals']] == ['-1','0']
assert [x['predicted_shift'] for x in r['pairs']] == ['0','-2']
print('x(x-1)+2tx = x(x-1+2t); endpoint sorted shifts [-1,-1], branch shifts [0,-2]')
middle = compare([Q(0), Q(1)], [Q(0), Q(1)])
assert middle['status'] == 'merged' and middle['intervals'][0]['multiplicity'] == 2
print('at t=1/2: double root 0; at t=1: two distinct real roots')
