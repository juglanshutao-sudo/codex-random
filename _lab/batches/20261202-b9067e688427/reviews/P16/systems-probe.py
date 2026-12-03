"""Usage: python -B systems-probe.py PROJECT. Node for the interoperability check."""
import json, pathlib, random, subprocess, sys
root=pathlib.Path(sys.argv[1]).resolve()
def cli(o,*args):
    return subprocess.run([sys.executable,'-B',str(root/'far.py'),'-','--json',*args],input=json.dumps(o),text=True,capture_output=True)
def matrix(A,B,m):
    return [[sum(x*y for x,y in zip(row,col))%m for col in zip(*B)] for row in A]
def matrix_value(a,c,n,m):
    d=len(c)
    if n<d:return a[n]%m
    I=[[int(i==j) for j in range(d)] for i in range(d)]
    F=[c]+I[:-1]; power=n-(d-1)
    while power:
        if power&1:I=matrix(I,F,m)
        F=matrix(F,F,m);power//=2
    return sum(x*y for x,y in zip(I[0],reversed(a)))%m
rng=random.Random(20261216)
for i in range(45):
    d=rng.randint(1,6);m=rng.choice([2,16,27,91,1001,2**74+8])
    a=[rng.randrange(-100,100) for _ in range(d)];c=[rng.randrange(-15,15) for _ in range(d)]
    if i%6==0:c[-1]=0
    n=rng.getrandbits(rng.choice([0,4,66,120,210]))
    obj={'initial':a,'coefficients':c,'index':str(n),'modulus':m}
    data=json.loads(cli(obj,'--trace').stdout)
    assert data['value']==matrix_value(a,c,n,m)
    p,q=data['start']['p'],data['start']['q']
    for step in data['trace']:
        k=int(step['index'])
        assert len(p)==d and len(q)==d+1
        assert step['bit']==k%2 and step['q'][0]==1
        p,q=step['p'],step['q']
    assert p[0]==data['value']
print('45 fresh degree 1–6 recurrences, 0–210-bit indices, composite/even/75-bit moduli: trace/companion matrix agree')
bad=cli({'initial':[],'coefficients':[1],'index':0,'modulus':2})
assert bad.returncode==2 and not bad.stdout
print('invalid input:',bad.returncode,bad.stderr.strip())
m=2**60+3;obj={'modulus':m,'index':'0','initial':[m-2],'coefficients':[1]}
raw=cli(obj).stdout
result=subprocess.run(['node','-p','JSON.parse(require("fs").readFileSync(0)).value.toString()'],input=raw,text=True,capture_output=True)
print("exact Python result:",json.loads(raw)['value'],"JS JSON.parse value:",result.stdout.strip())
