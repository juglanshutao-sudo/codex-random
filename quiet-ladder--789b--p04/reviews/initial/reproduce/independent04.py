from math import sin,pi,log1p,copysign,expm1,log,log10,floor,inf
from pathlib import Path
import csv
root=Path.cwd()
ref=list(csv.DictReader((root/'evidence/levels.csv').open()))
def measure(x):
    err=[0.,0.]; sig=sum(t*t for t in x)
    for t in x:
        c=max(-1.,min(1.,t))
        u=copysign(log1p(255*abs(c))/log(256),c)
        for i,v in enumerate((c,u)):
            k=floor(127.5*(1+v)+.5)
            zz=(2*k-255)/255
            y=copysign(expm1(log(256)*abs(zz))/255,zz) if i==1 and abs(zz)!=1 else zz
            err[i]+=(t-y)**2
    return [10*log10(sig/e) if e>0 else inf for e in err]
base=[sin(2*pi*i/16000) for i in range(16000)]
diff=0
for row in ref:
    db=int(row['peak_dbfs']); a=10**(db/20)
    z=measure([a*v for v in base])
    diff=max(diff,*(abs(val-float(row[name])) for val,name in zip(z,['linear_sqnr','mulaw_sqnr'])))
print('79 levels, max delta dB',diff)
assert diff<1e-7
print('square +/-1/255 FS or +/-1 FS',measure([1/255,-1/255]*100),measure([1,-1]*100))
prev=0; switches=[]
for j in range(-1400,-1099,1):
    db=j/100; a=10**(db/20); l,u=measure([a*v for v in base[::4]]); sign=1 if u>l else -1
    if prev and sign!=prev:switches.append(db)
    prev=sign
print('4000-angle-grid .01-dB sign change upper ends',switches)
