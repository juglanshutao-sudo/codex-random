"""Exact independent conversion of the rounded Bernstein coefficients to power form."""
from fractions import Fraction as Q
from math import comb
from pathlib import Path
from collections import Counter
import json,subprocess,sys,csv
def exact_q(a,n,x):
    b=[Q(float((-a)**(n-i)*(1-a)**i)) for i in range(n+1)]
    # k-th monomial coefficient is comb(n,k) times the k-th forward difference at 0.
    co=[]
    for k in range(n+1):
        co.append(comb(n,k)*b[0])
        b=[r-l for l,r in zip(b,b[1:])]
    v=Q()
    for c in reversed(co):
        v=x*v+c
    return v
def run_point(root,degree,x):
    cmd=[sys.executable,'-B','ledger.py','point','--root',root,'--degree',str(degree),'--t-hex',x.hex()]
    res=subprocess.run(cmd,capture_output=True,text=True)
    return res
for root,n,x in [('5/11',20,0.3),('3/8',12,0.375),('9/23',11,1.),('1/16',1,0.0),('1/3',20,float.fromhex('0x0.0000000000001p-1022'))]:
    obs=run_point(root,n,x)
    a,t=Q(root),Q(x)
    p,q=(t-a)**n,exact_q(a,n,t)
    print("point",root,n,x.hex(),"rc",obs.returncode,"P numerator/denominator bits",p.numerator.bit_length(),p.denominator.bit_length(),"Q bits",q.numerator.bit_length(),q.denominator.bit_length(),obs.stderr.strip())
    if obs.returncode==0:
        for row in json.loads(obs.stdout).values():
            assert Q(row['p'])==p and Q(row['q'])==q
            assert Q(row['evaluation'])+Q(row['storage'])==Q(row['total'])
counts=Counter()
with open('review-run/points.csv') as stream:
    for r in csv.DictReader(stream):
        a=Q(r['root']); n=int(r['degree']); x=Q(float.fromhex(r['t_hex'])); p=(x-a)**n; q=exact_q(a,n,x)
        assert int(r['sign_p'])==int(p>0)-int(p<0)
        assert int(r['sign_q'])==int(q>0)-int(q<0)
        counts[(str(a),n,r['method'],r['sign_path'])]+=1
print("all independently checked signs",sum(counts.values()),"nonempty root/degree/method/path bins",len(counts))
print("root 2/7, all degree-7 paths",[(k[2:],v) for k,v in sorted(counts.items()) if k[:2]==('2/7',7)])
print("summary keys",sorted(json.loads(Path('review-run/summary.json').read_text())))
