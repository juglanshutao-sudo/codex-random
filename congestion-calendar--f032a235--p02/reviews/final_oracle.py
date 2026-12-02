"""Independent deterministic J30 SGS, constructed exclusively from official records."""
from fractions import Fraction
from functools import cache
from pathlib import Path
from zipfile import ZipFile
import csv
import re
import statistics
import sys

frozen = Path(sys.argv[1])
raw = Path(sys.argv[2])
def rows(file):
    with file.open() as f:
        return list(csv.DictReader(f))

def plans(source):
    successors, duration, resource = {}, {}, {}
    for line in source.splitlines():
        if line.startswith(('PRECEDENCE RELATIONS:', 'REQUESTS/DURATIONS:', 'RESOURCEAVAILABILITIES:')):
            section = line
        elif re.fullmatch(r'\s*(?:\d+\s+)+\d+\s*', line):
            values = [int(x) for x in line.split()]
            if len(values)==7 and section=='REQUESTS/DURATIONS:':
                k, _, duration[k], *resource[k] = values
            elif section=='PRECEDENCE RELATIONS:':
                k, _, count, *successors[k] = values
                assert count==len(successors[k])
            elif section=='RESOURCEAVAILABILITIES:':
                capacities = values
    @cache
    def tail(j):
        return duration[j] + max(map(tail,successors[j]),default=0)
    parents = {j:{i for i,children in successors.items() if j in children} for j in duration}
    for switch in (False,True):
        horizon = sum(duration.values())
        available = [capacities.copy() for _ in range(horizon)]
        remaining = set(range(2,32))
        end = {1:0}
        special = 0
        while remaining:
            candidates = [j for j in remaining if parents[j] <= end.keys()]
            ratios = [Fraction(sum(resource[j][r] for j in candidates),c) for r,c in enumerate(capacities)]
            r = max(range(4),key=ratios.__getitem__)
            scarce = switch and ratios[r]>=4
            special += scarce
            j = min(candidates,key=lambda j:(-resource[j][r] if scarce else 0,-tail(j),j))
            for start in range(max((end[i] for i in parents[j]), default=0),horizon-duration[j]+1):
                if all(all(d<=cap for d,cap in zip(resource[j],tick)) for tick in available[start:start+duration[j]]):
                    break
            else:
                raise ValueError('no feasible slot')
            end[j]=start+duration[j]
            for tick in available[start:end[j]]:
                for r,d in enumerate(resource[j]):
                    tick[r] -= d
            remaining.remove(j)
        yield max(end.values()),special

opt = {}
for line in (raw/'j30opt.txt').read_text(encoding='latin-1').splitlines():
    match = re.fullmatch(r'\s*(\d+)\s+(\d+)\s+(\d+)\s+[\d.]+\s*',line)
    if match:
        group, number, makespan = match.groups()
        opt[f'j30{group}_{number}.sm'] = int(makespan)
records = {r['instance']:r for r in rows(frozen/'j30.csv')}
used, changes = [], []
with ZipFile(raw/'j30.zip') as z:
    assert len(records) == len(opt) == 480 and set(records) == set(opt) == set(z.namelist())
    for name,row in records.items():
        assert opt[name]==int(row['optimum'])
        source = z.read(name).decode('ascii')
        section = ''
        # The parser starts at the first model section, after the numeric project header.
        (fixed,_),(switched,scarce)=plans(source[source.index('PRECEDENCE RELATIONS:'):])
        assert (fixed,switched)==(int(row['fixed']),int(row['switch']))
        used.extend([name]*scarce)
        if fixed!=switched:
            changes.append((name,fixed,switched))
print("Independent official J30 optima/2 deterministic schedules matched: 480/960.")
print("Scarce selections:",used,"Changes:",changes)
assert len(used)==4 and len(changes)==1
holdout=rows(frozen/'test.csv')
for suffix in ('','4'):
    gain = [100*(1-int(r['switch'+suffix])/int(r['tail'+suffix])) for r in holdout]
    print('paired',suffix or 'single','mean',statistics.mean(gain),'win/tie/loss',sum(g>0 for g in gain),gain.count(0),sum(g<0 for g in gain))
