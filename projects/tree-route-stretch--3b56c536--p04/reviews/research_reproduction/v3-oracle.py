import csv,json,math,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
base=Path(sys.argv[1]); src=Path('evidence/census')
for f in ('summary.json','trees.csv'):assert (base/f).read_bytes()==(src/f).read_bytes()
rows=list(csv.DictReader((base/'trees.csv').open()));meta=json.loads((base/'summary.json').read_text())
coords=[(x,y) for y in range(3) for x in range(4)]
edges=[(i,j) for i,(x,y) in enumerate(coords) for j,(u,v) in enumerate(coords) if i<j and abs(x-u)+abs(y-v)==1]
assert edges==list(map(tuple,meta['edge_order']))
# Kirchhoff cofactor; exact determinant by Fraction Gaussian elimination.
L=[[Fraction(0)]*12 for _ in coords]
for i,j in edges:L[i][i]+=1;L[j][j]+=1;L[i][j]-=1;L[j][i]-=1
mat=[r[:-1] for r in L[:-1]];det=1
for k in range(11):
    lead=mat[k][k];det*=lead
    for i in range(k+1,11):
        fac=mat[i][k]/lead
        for j in range(k,11):mat[i][j]-=mat[k][j]*fac
assert det==len(set(r['mask'] for r in rows))==len(rows)==2415
metric={}; hist=Counter();roots=0
for r in rows:
    mask=int(r['mask']);d=[[0 if i==j else 100 for i in range(12)] for j in range(12)]
    assert mask.bit_count()==11 and mask>>17==0
    for k,(a,b) in enumerate(edges):
        if mask & (1<<k): d[a][b]=d[b][a]=1
    for k in range(12):
        for i in range(12):
            for j in range(12):d[i][j]=min(d[i][j],d[i][k]+d[k][j])
    assert max(map(max,d))<12
    ds=sorted(d[a][b] for a,b in edges); mean=Fraction(sum(ds),17); tail=ds[16]
    root=all(d[0][i]==x+y for i,(x,y) in enumerate(coords))
    assert mean==Fraction(r['edge_mean']) and tail==int(r['edge_p95'])==int(r['edge_max']) and str(root)==r['preserves_root_distances']
    roots+=root;hist[tail]+=1;metric[mask]=(mean,tail)
assert roots==meta['root_distance_preserving'] and {str(k):v for k,v in hist.items()}==meta['uniform_p95_counts']
a=metric[16339];b=metric[128362];assert a[0]<b[0] and a[1]>b[1]
print('Matrix-tree determinant',det,'unique valid masks',len(metric),'root-distance-preserving',roots,'p95 histogram',sorted(hist.items()),'opposing witnesses',a,b)
with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    for width,height,path,code in [(1,4,'line',0),(3,2,'ladder',0),(5,4,'budget',2)]:
        p=tmp/path
        result=subprocess.run([sys.executable,'-B','census.py',str(width),str(height),str(p)],text=True,capture_output=True)
        assert result.returncode==code
        if code==2:
            assert not p.exists(); print('Large rejected case',result.stderr.strip().splitlines()[-1])
        else:
            m=json.loads((p/'summary.json').read_text()); print(path,m['trees'],m['uniform_p95_counts'],m['strict_metric_reversal'])
            assert m['trees']==(1 if path=='line' else 15)
