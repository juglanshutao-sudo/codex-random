"""Run under Python, with cwd set to the pinned project snapshot."""
from collections import defaultdict
import csv
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np
from scipy.stats import CensoredData, ecdf

def cli(*args):
    return subprocess.check_output([sys.executable,'-B','mirror.py',*map(str,args)],text=True)
def observable(t,c): return (min(t,c),'E' if t<=c else 'C')
finite=range(7)
options=defaultdict(set)
for t,c in product(range(8),finite): options[observable(t,c)].add(c)
rng=random.Random(33107)
tables=[[(0,'E'),(0,'C'),(2,'E'),(2,'E'),(3,'C')],[(1,'E'),(1,'E'),(2,'C'),(3,'E')],[(1,'E'),(2,'C'),(5,'C'),(9,'C')]]
tables+= [[(rng.randrange(4),rng.choice('EC')) for i in range(rng.randrange(2,7))] for j in range(15)]
checked=0; ncurves=0; witnesses=0
with TemporaryDirectory() as q:
    tmp=Path(q); csvfile=tmp/'example.csv'
    for rows in tables:
        L=max(6,max(x for x,_ in rows)+1)
        opts=options if L==6 else defaultdict(set)
        if opts is not options:
            for t,c in product(range(L+2),range(L+1)): opts[observable(t,c)].add(c)
        comp=list(product(*(opts[r] for r in rows)))
        checked+=len(comp); k=(len(rows)-1)//2
        medset={sorted(v)[k] for v in comp}
        csvfile.write_text('time,status\n'+''.join(f'{x},{s}\n' for x,s in rows))
        study=json.loads(cli('analyze',csvfile,'--json'))
        # Original events withdraw at clock 2*x, then original censorings appear
        # as target events at 2*x+1. This fits an off-the-shelf right-censored ECDF.
        rr=ecdf(CensoredData(uncensored=[2*x+1 for x,s in rows if s=='C'],right=[2*x for x,s in rows if s=='E']))
        for r in study['rows']:
            np.testing.assert_allclose(float(Fraction(r['corrected'])),rr.sf.evaluate(2*r['time']+1),atol=1e-14)
            ncurves+=1
        m=sorted(medset)[len(medset)//2]
        out=json.loads(cli('bounds',csvfile,'--median',m,'--horizon',L-1,'--json'))
        assert out['median_lower']==min(medset)
        assert (max(medset)==L and out['median_upper'] is None) or max(medset)==out['median_upper']
        assert medset==set(range(min(medset),max(medset)+1))
        for r in out['survival']:
            vals=[Fraction(sum(c>r['time'] for c in v),len(v)) for v in comp]
            assert (min(vals),max(vals))==(Fraction(r['G_min']),Fraction(r['G_max']))
        for tag in ('short','late','target'):
            assert [observable(v['T_'+tag],v['C_'+tag]) for v in out['witnesses']]==rows
            if tag=='target': assert sorted(v['C_target'] for v in out['witnesses'])[k]==m
            witnesses+=1
        if rows==tables[1]:
            assert study['corrected_median']==2 and out['median_upper'] is None
            wide=json.loads(cli('bounds',csvfile,'--median',10**30,'--horizon',10**30,'--json'))
            assert [observable(v['T_target'],v['C_target']) for v in wide['witnesses']]==rows
            assert sorted(v['C_target'] for v in wide['witnesses'])[k]==10**30
            print('One observed cohort: reverse KM median 2; same observations admit largest requested median 10^30, plus lower witness 1.')
    study=tmp/'replayed'; cli('study','--out',study)
    for filename in ('summary.csv','population.csv','replicates.csv'):
        assert (study/filename).read_bytes()==(Path('evidence/study')/filename).read_bytes()
    print('Default study: all 3 saved CSV files match exactly, 24 scenarios, 6000 replicate rows.')
    with (study/'population.csv').open() as inp:
        day3={r['mode']:r for r in csv.DictReader(inp) if (r['event'],r['censor'],r['width'],r['time'])==('standard','routine','1','3')}
    for mode,r in day3.items():
        assert Fraction(r['G_truth'])==Fraction(2,5)
        print('Known G(3)=2/5;',mode,r['G'])
print('Distinct input tables (including random draws):',len({tuple(x) for x in tables}),'total cases',len(tables),'compatible C allocations enumerated',checked,'complete witness projections',witnesses,'SciPy tie-resolved timepoints',ncurves)
