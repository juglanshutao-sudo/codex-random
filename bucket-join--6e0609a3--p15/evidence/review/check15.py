import subprocess,struct,json,os,sys
from pathlib import Path
from collections import Counter
from random import Random
p=Path(sys.argv[1]); o=Path('/tmp/6e-review-systems/join');o.mkdir(exist_ok=True);tmp=o/'work';tmp.mkdir(exist_ok=True)
def frame(key,payload):
    key=(b'\0' if key is None else b'\x01'+int(key).to_bytes(8,'big',signed=True) if type(key)==int else b'\x02'+key.encode())
    body=len(key).to_bytes(4,'big')+key+payload.encode();return len(body).to_bytes(4,'big')+body
def decoded(data):
    pos=0; rows=[]
    while pos<len(data):
        n=int.from_bytes(data[pos:pos+4],'big');k=int.from_bytes(data[pos+4:pos+8],'big');tag=data[pos+8]
        assert 0<n<=95 and tag in (1,2);a=data[pos+9:pos+8+k];b=data[pos+8+k:pos+4+n]
        rows.append((int.from_bytes(a,'big',signed=True) if tag==1 else a.decode(),b.decode()))
        pos+=n+4
    assert pos==len(data) and len(rows)%2==0
    for x,y in zip(rows[::2],rows[1::2]):
        assert x[0]==y[0];yield x[0],x[1],y[1]
g=Random(6479);keys=[None,'','é','e\u0301','x\x00y','\n',-2**63,2**63-1,0,'0','宏','hot','hot','hot','hot','hot']
def build(n,prefix):
    return [(g.choice(keys),prefix+str(g.randrange(11))+'\0|\n') for _ in range(n)]
left=build(208,'订单');right=build(267,'报价')
l,r,z=(o/'left',o/'right',o/'result');l.write_bytes(b''.join(frame(*x) for x in left));r.write_bytes(b''.join(frame(*x) for x in right))
want=Counter((k,a,b) for k,a in left for q,b in right if k is not None and k==q)
base=[str(p/'.build/bucketjoin'),str(l),str(r),'--tmp',str(tmp),'--record-max','95','--budget','360','--fanout','4','--max-depth','3']
def run(*opts,env=None):return subprocess.run(base+list(opts),capture_output=True,text=True,env=env)
res=run('--output',str(z));assert res.returncode==0,res.stderr
s=json.loads(res.stdout); got=Counter(decoded(z.read_bytes()));assert got==want and s['pairs']==sum(want.values()) and s['managed_peak_used_bytes']<=360 and not list(tmp.iterdir())
print('mixed typed bag, independent codec and nested-loop oracle:',s)
s2=run();assert json.loads(s2.stdout)['pairs']==sum(want.values())
old=z.read_bytes();r.write_bytes(r.read_bytes()+b'\x00')
res=run('--output',str(z));assert res.returncode!=0 and z.read_bytes()==old and not list(tmp.iterdir());print('late truncation:',res.stderr.strip(),'; prior result preserved')
r.write_bytes(b''.join(frame(*x) for x in right))
res=run(env={**os.environ,'TMPDIR':str(o/'missing-default-path')});print('explicit usable --tmp with absent TMPDIR:',res.returncode,(res.stderr or res.stdout).strip())
