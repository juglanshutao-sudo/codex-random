import csv, json, math, random, statistics, subprocess
from fractions import Fraction
from pathlib import Path
raw=list(csv.DictReader(open('../run/trials.csv')))
def check(row):
    s=random.Random(int(row['seed']))
    assert int(row['truth'])==s.randint(-50000,50000)
    offset=int(row['truth'])
    n=int(row['probes'])
    ff,rf,mf,mr={'S':(2000,2000,4000,4000),'Q':(2000,2000,8000,2000),'F':(8000,2000,4000,4000)}[row['regime']]
    # Recover quantiles from uniforms independently, without the experiment's stamp/estimate functions.
    pairs=[(ff+round(-math.log(1-s.random())/(1/mf)),rf+round(-math.log(1-s.random())/(1/mr))) for _ in range(n)]
    shortest=min(pairs,key=sum)
    lo=offset-min(r for f,r in pairs); hi=offset+min(f for f,r in pairs)
    expected=(lo,hi,(lo+hi)/2,offset+(shortest[0]-shortest[1])/2,offset+statistics.median((f-r)/2 for f,r in pairs))
    assert expected==tuple(float(row[k]) for k in ['lower','upper','intersection','minimum_rtt','median_midpoint'])
for row in raw: check(row)
q=[r for r in raw if r['regime']=='Q' and r['probes']=='32'];rank=math.ceil(0.95*len(q))-1
print('rows',len(raw),'Q32 independently recovered p95s:',*[sorted(abs(float(r[k])-int(r['truth'])) for r in q)[rank] for k in ['intersection','minimum_rtt','median_midpoint']])
path=Path('../correlated.csv')
# first trace symmetric; all others perfectly anticorrelated, with zero forward and long reverse.
with path.open('w') as out:
    w=csv.writer(out);w.writerow(('t1','t2','t3','t4'))
    for i in range(32):
        t1=10**30+i*1000; t=7; f,r=(30,30) if i==0 else (0,100); d=13
        w.writerow((t1,t1+t+f,t1+t+f+d,t1+f+d+r))
p=subprocess.run(['python','-B','experiment.py','inspect',str(path)],capture_output=True,text=True,check=True)
a=json.loads(p.stdout);print('correlated input',a);assert Fraction(a['intersection'])==-8 and Fraction(a['minimum_rtt'])==7
p=subprocess.run(['python','-B','experiment.py','inspect','examples/offset-step.csv'],capture_output=True,text=True)
assert p.returncode==2;print(p.returncode,p.stderr.strip())
