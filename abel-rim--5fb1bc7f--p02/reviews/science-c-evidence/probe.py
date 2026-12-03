"""Run with python from the project root after the full study."""
import csv,gzip,json,sys,subprocess,tempfile
from pathlib import Path
from statistics import mean
from math import exp,sqrt
from scipy.integrate import quad
import numpy as np
from collections import defaultdict
root=Path(sys.argv[1])
with gzip.open(root/'trials.csv.gz','rt') as f:
    rows=list(csv.DictReader(f))
print('header',list(rows[0]),len(rows))
with gzip.open(root/'observations.csv.gz','rt') as f: print('observations',sum(1 for _ in f)-1)
with (root/'conditions.csv').open() as f: print('aggregate',sum(1 for _ in f)-1)
print('first row',rows[0])
for n in (32,64):
  for width,sep,noise in [(1.35,0,.05),(.65,4,.01),(.65,8,0)]:
    group=defaultdict(list)
    for r in rows:
      if (int(r['cells']),float(r['width']),int(r['separation']),float(r['noise']))==(n,width,sep,noise):
        group[float(r['lambda'])].append(r)
    for l in (0.,.06,1.):
      records=group[l]
      if records: print('condition',n,width,sep,noise,l,len(records),mean(float(r['rmse']) for r in records),[r['resolved'] for r in records].count('1'))
for width in (.65,.05,.01,.005,.001):
  n=32
  with tempfile.TemporaryDirectory() as d:
    output=Path(d)/'shell.csv'
    subprocess.run([sys.executable,'rim.py','synth',str(output),'--cells',str(n),'--width',str(width),'--separation','0','--noise','0'],check=True)
    r=list(csv.DictReader(output.open()))[n//2]
    b=float(r['radius'])
    sigma=width/n
    # At b equal to the shell center, change LOS coordinate to u=z/sqrt(2*b*sigma).
    # The exponent uses a rationalized radial difference. Cut where density is <exp(-128).
    unit=sqrt(2*b*sigma)
    upper=min(sqrt(1-b*b),sqrt((b+16*sigma)**2-b*b))/unit
    decision=2*unit*quad(lambda u:exp(-.5*(2*b*u*u/(sqrt(b*b+(unit*u)**2)+b))**2),0,upper,epsabs=1e-13)[0]
    clean=float(r['clean'])
    print('width',width,'clean',clean,'reference',decision,'relative_error',clean/decision-1,'cell_average',r['truth'])
