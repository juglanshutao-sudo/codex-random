from pathlib import Path
from fractions import Fraction as F
import csv,itertools,json,math,statistics,subprocess
n=Path.cwd().name[-2:]
def rows(path): return list(csv.DictReader(Path(path).open()))
def rerun(path):
    r=subprocess.run(['python3','-B','plan.py',path,'--curve','--verify'],capture_output=True,text=True,check=True)
    return json.loads(r.stdout)
fits=[float(r['fitted_rho']) for r in rows('reproduction/prefixes.csv') if r['train']=='2400']
rates=[(.8,.75),(1,1.2),(1.2,.85),(1.35,1.4),(1.55,1.1),(1.7,1.55),(1.95,1.05),(2.1,1.7)]
for row in rows('transfer-new.csv'):
    future=float(row['future_rho'])
    gains=[]
    for fit in fits:
        terms=[]
        for h,a in rates:
            for i,j in itertools.product((0,1),repeat=2):
                p=math.exp(-h-a)*h**i*a**j
                d=(1 if i!=j else -1)*math.exp(-h-a)*h*a
                terms.append((p+future*d)*math.log((p+fit*d)/p))
        gains.append(math.fsum(terms)/8)
    m=statistics.mean(gains); half=2.02269092003676*statistics.stdev(gains)/math.sqrt(40)
    delta=max(abs(float(row[col])-val) for col,val in zip(('mean_expected_gain','mc_lo95','mc_hi95'),(m,m-half,m+half)))
    assert delta<1e-12 and int(row['training_histories_with_positive_expected_gain'])==sum(g>0 for g in gains)
    print(f'future={future:g}, independent mean={m:+.10f}, interval endpoint max difference={delta:.2g}, positive={sum(g>0 for g in gains)}')
