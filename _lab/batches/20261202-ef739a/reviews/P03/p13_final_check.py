"""Exact collision markers in the pencil x(x-e)(x-1+2t)."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from rootlab import Q, compare
for e in (Q(1,16),Q(1,2**100)):
    result = compare([Q(0),e,Q(1)],[Q(0),-2*e,Q(2)])
    path = result['path']
    events = [(1-e)/2,Q(1,2)]
    assert len(path['events']) == 2
    for target, record in zip(events, path['events']):
        assert Q(record['lo']) <= target <= Q(record['hi']) and record['order'] == 2
    samples = [Q(record['sample_t']) for record in path['regions']]
    bounds = [Q(0),*events,Q(1)]
    print('e', e, 'events',len(events),'regions',len(samples),flush=True)
    assert all(any(lo < sample < hi for sample in samples) for lo,hi in zip(bounds,bounds[1:])), 'open region missing'
    assert all(record['real_roots']==3 for record in path['regions'])
