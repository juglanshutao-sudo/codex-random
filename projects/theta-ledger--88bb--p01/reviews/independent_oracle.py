import csv, math, random, pathlib, statistics
from collections import defaultdict
mask=(1<<64)-1
def rank(i,s):
    x=i^s
    x=((x^(x>>30))*0xbf58476d1ce4e5b9)&mask
    x=((x^(x>>27))*0x94d049bb133111eb)&mask
    return x^(x>>31)
rows=list(csv.DictReader(open('evidence/trials.csv')))
by_key=defaultdict(list)
for r in rows:
    by_key[r['case'],int(r['k']),r['method']].append(r)
    assert int(r['bytes_a']) <= 8*int(r['k']) and int(r['bytes_b']) <= 8*int(r['k'])
checked=0
for (_,k,method),case in by_key.items():
    for idx in (0,17,200):
        r=case[idx]
        n,c,a=int(r['union']),int(r['intersection']),int(r['a'])
        A=set(range(a));B=set(range(c))|set(range(a,n))
        rng=random.Random(int(r['seed']));salt=rng.getrandbits(64)
        if not n: ans=1.0
        elif not A or not B: ans=0.0
        elif method=='bottom':
            top=sorted(range(n),key=lambda i:rank(i,salt))[:k]
            ans=sum(i in A&B for i in top)/len(top)
        else:
            agree=0
            for lane in range(k):
                salt=rng.getrandbits(64)
                # First-ranked item over union belongs to both iff minima coincide.
                agree+=(min(range(n),key=lambda i:rank(i,salt)) in A&B)
            ans=agree/k
        assert ans==float(r['estimate'])
        checked+=1
primary=[]
for method in ('bottom','minhash'):
    cell=by_key['primary',64,method]
    mse=statistics.mean((float(r['estimate'])-1/3)**2 for r in cell)
    primary.append(math.sqrt(mse))
print('manual scalar pure integer sample',checked,'matched; fixed-width cap checked for',len(rows),'rows')
print('primary',len(cell),primary,'ratio',primary[0]/primary[1])
for k in (16,64,128):
 for m in ('bottom','minhash'):
    assert [r['estimate'] for r in by_key['large_balanced',k,m]] == [r['estimate'] for r in by_key['large_skewed',k,m]]
print('all paired balance controls match')
