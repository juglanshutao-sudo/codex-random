from math import pi,sqrt,sin,cos,cosh,tanh
import csv,gzip,statistics,json
from scipy.optimize import brentq
truth={r['case']:r for r in csv.DictReader(open('../run/truth.csv'))}
delta={t:0.0 for t in ('pinned','left_clamped','both_clamped')}
for row in csv.DictReader(open('../run/supports.csv')):
    data=truth[row['case']]; support=row['support']; L,mu,T,D=(float(data[k]) for k in ('L_m','mu_kg_m','true_t_N','true_d_Nm2'))
    def char(b):
        a=sqrt(b*b+T*L*L/D)
        if support=='both_clamped':
            return 2*a*b*(1/cosh(a)-cos(b))+(a*a-b*b)*tanh(a)*sin(b)
        if support=='left_clamped':
            return a*sin(b)-b*tanh(a)*cos(b)
        return sin(b)
    roots=[]; prev=.1
    for i in range(11,2501):
        curr=i/100
        if char(prev)*char(curr)<0:
            b=brentq(char,prev,curr)
            k=b/L;roots.append(sqrt((T*k*k+D*k**4)/mu)/(2*pi))
            if len(roots)==5:break
        prev=curr
    assert len(roots)==5
    delta[support]=max(delta[support],*(abs(float(row['f%d_Hz'%n])/f-1) for n,f in enumerate(roots,1)))
print('analytical characteristic determinant vs 405 finite element frequencies, worst per support:',delta)
assert max(delta.values())<.001
# Direct uncentered normal-equation solution for four modes, first two directly differenced.
errors=[]; string=[]; hits4=hits2=0
for row in csv.DictReader(gzip.open('../run/spectra.csv.gz','rt')):
    if float(row['amplitude'])!=.005:continue
    d=truth[row['case']]; L,mu,T,D=map(float,[d[k] for k in ('L_m','mu_kg_m','true_t_N','true_d_Nm2')])
    y=[4*mu*L*L*(float(row['f%d_Hz'%i])/i)**2 for i in range(1,5)]; x=(1,4,9,16)
    c=(4*sum(u*v for u,v in zip(x,y))-sum(x)*sum(y))/(4*sum(u*u for u in x)-sum(x)**2)
    t=(sum(y)-sum(x)*c)/4
    errors.append(abs(t/T-1));string.append(abs(y[0]/T-1))
    hits4+=abs(c*(L/pi)**2/D-1)<=.1;hits2+=abs((y[1]-y[0])/3*(L/pi)**2/D-1)<=.1
print('primary H1, H2',statistics.median(errors)/statistics.median(string),hits4,hits2,len(errors))
assert (hits4,hits2,len(errors))==(6764,4151,6912)
import subprocess
d=truth['C14']
p=subprocess.run(['python','-B','spoke.py','--length',d['L_m'],'--mu',d['mu_kg_m'],'--modes','1','2','3','4','--hz',*[str(1.02*float(d['f%d_Hz'%i])) for i in range(1,5)]],check=True,capture_output=True,text=True)
print('shared +2% input error C14',p.stdout)
