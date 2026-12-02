from fractions import Fraction as F
from pathlib import Path
import csv,gzip,math,subprocess,sys

src=Path(sys.argv[1]); dst=Path(sys.argv[2]); n=7; initial=0b1011010
subprocess.run([sys.executable,'-B',str(src/'spin_window.py'),'-L',str(n),'--beta-j',str(math.log(2)/4),'--initial','1011010','--steps','22','--out',str(dst)],check=True)
with gzip.open(dst/'curves.csv.gz','rt') as inp: obs=[r for r in csv.DictReader(inp) if r['kernel']=='heatbath']
sites=range(n); states=range(1<<n)
spin=lambda s,i: 2*((s>>(i%n))&1)-1
energy=[-sum(spin(s,i)*spin(s,i+1) for i in sites) for s in states]
mag=[sum(spin(s,i) for i in sites) for s in states]
mass=[int(s==initial) for s in states]; den=1; maxerr=[0.,0.]
for r in obs:
    for j,(field,measure) in enumerate([('energy',energy),('magnetization',mag)]):
        expected=F(sum(v*o for v,o in zip(mass,measure)),n*den)
        maxerr[j]=max(maxerr[j],abs(float(expected)-float(r[field])))
    result=[0]*len(mass)
    for s in states:
        for i in sites:
            yes=3+(spin(s,i-1)+spin(s,i+1))//2
            result[s|1<<i]+=mass[s]*yes
            result[s&~(1<<i)]+=mass[s]*(6-yes)
    den*=6*n; mass=result
assert len(obs)==23 and max(maxerr)<1e-12
print('odd spin exact conditional replacement, rows,max errors',len(obs),maxerr)
subprocess.run([sys.executable,'-B',str(src/'analytic_check.py'),str(dst)],check=True)
