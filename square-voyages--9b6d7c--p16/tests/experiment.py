"""Emit deterministic rows comparing unfolded words with independent local integration."""
import csv
import itertools
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.voyages import solve
from walker import walk

surfaces = {
    'torus': ([1],[1]),
    'three-square': ([2,1,3],[3,2,1]),
    'directed-cycle': ([2,3,1],[1,2,3]),
    'two-components': ([2,1,3,4],[3,2,1,4]),
    'four-noncommuting': ([2,3,4,1],[1,3,2,4]),
}
speeds = [(1,0),(0,-1),(1,1),(-1,1),(-1,-1),(2,1),(1,-2),(4,2),(-2,4),(3,5)]
starts = [('1/2','1/3'),('1/2','1/2'),('1/7','2/5')]
writer = csv.writer(sys.stdout,lineterminator='\n')
writer.writerow('surface h v sheet x y dx dy kind base_period word_time walked_time segments base_only_correct'.split())
for name, (h,v) in surfaces.items():
    for sheet, (x,y), (dx,dy) in itertools.product(range(1,len(h)+1), starts, speeds):
        d=dict(h=h,v=v,sheet=sheet,x=x,y=y,dx=dx,dy=dy)
        cert=solve(d)
        events=walk(d)
        assert events == [[s['t1'],s['sheet'],s['edge'],*s['to']] for s in cert['segments']], d
        for c in cert['components']:
            corner_sizes = sorted(cert['vertices'][i-1]['angle_turns'] for i in c['vertices'])
            assert corner_sizes == sorted(map(len,c['commutator_cycles'])), d
        ok = ('yes' if cert['time']==cert['base_period'] else 'no') if cert['kind']=='return' else 'inapplicable'
        writer.writerow([name,' '.join(map(str,h)),' '.join(map(str,v)),sheet,x,y,dx,dy,cert['kind'],
                         cert['base_period'],cert['time'],events[-1][0],len(events),ok])
