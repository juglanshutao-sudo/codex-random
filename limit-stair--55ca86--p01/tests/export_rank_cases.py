"""Export Python rank cases for independent verification in base R."""
import csv
import sys
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from analyze import load
from rkm import estimate, staircase

writer=csv.writer(sys.stdout)
writer.writerow(['filename','arm','n','p','r','s','lo','hi','upper_closed','minimum_coverage'])
for path,arm in [('demo/atrazine-june.csv',None),('demo/v2/one_low.csv',None),
                 ('evidence/v3/study/paired_sample.csv',None),('evidence/v3/study/paired_sample.csv',.25),
                 ('demo/tied.csv',None)]:
    rows=[r for r in load(ROOT/path,0) if arm is None or r['limit']==arm]
    s=staircase([r['value'] for r in rows],[r['status']=='detect' for r in rows])
    for p in (.1,.5,.9):
        a=estimate(s,p)['population_interval']
        writer.writerow([path,arm,len(rows),p,*a['ranks'],*a['ci95'],int(a['upper_closed']),
                         a['complete_sample_coverage_lower_bound']])
