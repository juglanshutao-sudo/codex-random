import csv, gzip, itertools, math
from collections import Counter
orders=list(itertools.permutations((0,1,2)))
counts=Counter(); strict=Counter();first={}; unique=set()
for w in itertools.combinations_with_replacement(range(1,49),3):
    total=sum(w)
    if not 8<=total<=50:continue
    unique.add(tuple(a//math.gcd(*w) for a in w))
    before=[None]*len(orders);oldstrict=False
    for h in range(3,32):
        base,rem=zip(*(divmod(h*a,total) for a in w))
        seats=h-sum(base)
        newstrict=len(set(rem))==3
        for j,order in enumerate(orders):
            val=list(base)
            for x in sorted(order,key=lambda i:-rem[i])[:seats]:val[x]+=1
            if h>3 and any(x>y for x,y in zip(before[j],val)):
                counts[order]+=1
                if oldstrict and newstrict:
                    strict[order]+=1
                    k=(total,*w,h-1)
                    first[order]=min(k,first.get(order,k))
            before[j]=val
        oldstrict=newstrict
print('unique ratios',len(unique),'raw loss totals and strict counts by priority',[(p,counts[p],strict[p]) for p in orders]);print('first strict across orders',set(first.values()))
assert counts[orders[0]]==2990 and len(unique)*28==83104 and set(strict.values())=={1649}
