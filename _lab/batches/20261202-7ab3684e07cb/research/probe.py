from collections import Counter
from fractions import Fraction as F
from math import comb
import numpy as np
from scipy.optimize import linprog
from math import cos,pi

def fec():
    n,L,b=24,6,2
    for gap in [3,4,5,6,7,8,9,12]:
        ncases,fail,res=0,0,0
        for a in range(n-gap-b+1):
            losses= [a+i for i in range(b)]+[a+gap+i for i in range(b)]
            hist=Counter(x%L for x in losses)
            remaining=sum(v for v in hist.values() if v>1)
            fail+=remaining>0
            res+=remaining
            ncases+=1
        print('fec',gap,ncases,fail,res/ncases)

def stft():
    m=32
    for h in [16, 24, 32]:
        w=np.array([1e-2+(1-cos(2*pi*i/m))/2 for i in range(m)])
        w=w*np.sqrt(m/np.dot(w,w))
        d=np.bincount(np.arange(m)%h,weights=w*w,minlength=h)
        print('stft', h, float(d.min()), np.sqrt(np.mean(1/d)), 1/np.sqrt(d.min()))

def ski():
    B=6
    for H in range(6,16):
        A=np.array([[(t if t<j else j-1+B)/min(B,t) for j in range(1,H+2)] for t in range(1,H+1)])
        res=linprog([0]*(H+1)+[1],A_ub=np.column_stack((A,-np.ones(H))),b_ub=np.zeros(H),A_eq=[[1]*(H+1)+[0]],b_eq=[1],method='highs')
        print('ski',H,round(res.fun,8), np.flatnonzero(res.x[:-1]>1e-8)+1,round(res.x[-2],8))

def bern():
    for a in [F(2,7),F(1,3),F(3,8)]:
        n=7
        bs=[(-a)**(n-i)*(1-a)**i for i in range(n+1)]
        bh=list(map(float,bs))
        for k in [5,10,15,20]:
            x=float(a+F(1,2**k)); t=F(x)
            p=(t-a)**n
            q=sum(F(c)*comb(n,i)*(1-t)**(n-i)*t**i for i,c in enumerate(bh))
            v=bh.copy()
            while len(v)>1:v=[(1-x)*b+x*c for b,c in zip(v,v[1:])]
            print('bern',a,k,'data/target',float(abs(q-p)/abs(p)),'arithmetic/target',float(abs(F(v[0])-q)/abs(p)), 'true', float(p),'stored',float(q))
fec();stft();ski();bern()
