import csv
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from analyze import load
from rkm import staircase, estimate

writer = csv.writer(sys.stdout)
writer.writerow(['filename','p','point'])
for path in ('demo/atrazine-june.csv','evidence/study/first_sample.csv','demo/tied.csv'):
    rows=load(ROOT/path,0)
    step=staircase([r['value'] for r in rows],[r['status']=='detect' for r in rows])
    for p in (.1,.25,1/3,.5,.75,.9):
        writer.writerow([path,p,estimate(step,p)['point']])
