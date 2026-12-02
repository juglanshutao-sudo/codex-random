from itertools import product
C=[[0,5,4],[1,0,1],[4,1,0]]
margs=[x for x in product(range(1,5),repeat=3) if sum(x)==7]
def nw(a,b):
    a=list(a);b=list(b);x=[[0]*3 for _ in range(3)]
    for i,j in product(range(3),repeat=2):
        n=min(a[i],b[j]);x[i][j]=n;a[i]-=n;b[j]-=n
    return x
def plans(a,b):
    if len(a)==1:
        yield [b];return
    for r in product(*(range(v+1) for v in b)):
        if sum(r)==a[0]:
            for rest in plans(a[1:],tuple(v-u for v,u in zip(b,r))):
                yield [r]+rest
def cost(x):
    return sum(u*v for cr,xr in zip(C,x) for u,v in zip(cr,xr))
regions={}
for a,b in product(margs,repeat=2):
    x=nw(a,b);y=min(plans(a,b),key=cost)
    regions.setdefault(cost(x)-cost(y),(a,b,x,y))
print('pairs',len(margs)**2)
for g,v in sorted(regions.items()): print(g,v,cost(v[2]),cost(v[3]))
