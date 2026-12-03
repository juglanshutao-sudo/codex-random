from pathlib import Path
from fractions import Fraction as F
import csv,itertools,json,math,statistics,subprocess
n=Path.cwd().name[-2:]
def rows(path): return list(csv.DictReader(Path(path).open()))
def rerun(path):
    r=subprocess.run(['python3','-B','plan.py',path,'--curve','--verify'],capture_output=True,text=True,check=True)
    return json.loads(r.stdout)
published=rows('coverage-new.csv')
for row in published:
    trials=int(row['n']);width=float(row['width']);q=10**(-width)
    p=(1-q)**trials; cdf=0.;probs=[]
    for s in range(500):
        previous=cdf;cdf+=p
        if cdf>=.025 and 1-previous>=.025: probs.append(p)
        p*=q*(trials+s)/(s+1)
    diff=abs(math.fsum(probs)-float(row['exact_coverage']))
    assert diff<2e-12
    print(f'n={trials}, width={width}, direct negative-binomial acceptance coverage={sum(probs):.12f}, difference={diff:.2g}')
