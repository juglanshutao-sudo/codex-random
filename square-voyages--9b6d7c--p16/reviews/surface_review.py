import sys,math,json,subprocess
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from src.voyages import solve
checks=0
for n in (1,5,8,12,24):
 for right,up in ((1,2),(2,4),(0,0)):
  h=[1+(s+right)%n for s in range(n)];v=[1+(s+up)%n for s in range(n)]
  for dx,dy in ((0,-8),(9,0),(4,-6),(-6,-4),(31,-32)):
   d=math.gcd(dx,dy);a,b=dx//d,dy//d
   step=right*a+up*b;period=F(n//math.gcd(step,n),d)
   for sheet in set([1,n]):
    data=dict(h=h,v=v,x='1/103',y='1/107',sheet=sheet,dx=dx,dy=dy)
    ans=solve(data)
    assert ans['kind']=='return' and F(ans['time'])==period,(data,ans)
    assert ans['segments'][-1]['sheet']==sheet and ans['segments'][-1]['to']==['1/103','1/107']
    assert len(ans['components'])==math.gcd(math.gcd(n,right),up)
    assert all(c['genus']==1 for c in ans['components'])
    assert [s for s in ans['orbit']]==[1+(sheet-1+k*step)%n for k in range(int(period*d))]
    checks+=1
print(checks,'cyclic-cover formula checks: exact orbit and time, component count and genus 1')
d=dict(h=[2,1,3],v=[3,2,1],x='1/4',y='3/4',sheet=1,dx=-2,dy=2)
p=subprocess.run([sys.executable,'-B','voyage.py','-'],input=json.dumps(d),capture_output=True,text=True,check=True)
r=json.loads(p.stdout);assert r['time']=='1/8' and r['vertex']=={'sheet':1,'corner':'NW','class':1}
d['dy']=0;d['dx']=0
p=subprocess.run([sys.executable,'-B','voyage.py','-'],input=json.dumps(d),capture_output=True,text=True);assert p.returncode==2
print('nonprimitive NW vertex at 1/8; zero vector rejected')
