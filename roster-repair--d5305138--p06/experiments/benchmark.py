"""Frozen comparative harness; input paths relative to the project root."""
import json
import platform
import sys
from copy import deepcopy
from pathlib import Path
from statistics import median
from time import perf_counter

P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P))
from experiments.v1_baseline import solve as old
from roster import solve as new


def read(name):
    return json.loads((P/name).read_text())


def matrix():
    week=read('examples/club-week.json')
    hard=deepcopy(week)
    hard['baseline']={'desk-1':'Jo','tech-1':'Kai','desk-5':'Kai'}
    hard['locked']=['desk-1','tech-1']
    trivial=deepcopy(week)
    trivial['slots']=trivial['slots'][:1]
    for e in trivial['employees']:
        e['available']=['desk-1']
    return {'week':week,'illness':read('evidence/illness/session.json'),
            'contradictory_pin':read('evidence/conflict/session.json'),
            'partial_published':hard,'single':trivial,
            'ten_day_exploratory':read('examples/ten-day-repair.json')}


def run():
    result=[]
    for label,p in matrix().items():
        for version,fn in [('V1',old),('V3',new)]:
            times=[]
            for _ in range(3):
                start=perf_counter()
                r=fn(p,nodes=12000)
                times.append(round(1000*(perf_counter()-start),4))
            result.append(dict(case=label,version=version,budget=12000,status=r['status'],
                               objective=r['objective'],nodes=r['nodes'],wall_ms=times,median_ms=median(times)))
    return dict(python=platform.python_version(),cases=result)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
