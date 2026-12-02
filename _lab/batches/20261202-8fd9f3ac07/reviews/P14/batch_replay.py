"""Independent single/batch cross-check and cold-process timing on two additional corpora."""
from pathlib import Path
import sys,tempfile,json,subprocess,statistics,time,random

def invoke(*args,input=None):
    return subprocess.run([sys.executable,'-B','shelf.py',*args],input=input,capture_output=True)
with tempfile.TemporaryDirectory() as td:
    d=Path(td); binary=random.Random(25203).randbytes(13103)
    for name,data in [('binary',binary+b'\x00\xff\x00'+binary[:200]),('repetitive',(b'ababa\0'+ '字'.encode())*1204)]:
        src,idx=d/(name+'.dat'),d/(name+'.bws')
        src.write_bytes(data)
        assert invoke('build',src,idx).returncode==0
        src.unlink()
        queries=[('locate','hex','00ff00'),('count','text',''),('trace','text','aba'),('count','text','字'),('count','text','字'),('locate','text','aba')]
        lines=[json.dumps({'op':op,k:v}) for op,k,v in queries]
        one=[];batch=[];single=[]
        for _ in range(3):
            t=time.perf_counter()
            results=[]
            for op,k,v in queries:
                r=invoke(op,idx,*(['--hex',v] if k=='hex' else [v]))
                assert r.returncode==0
                res=json.loads(r.stdout);pat=bytes.fromhex(v) if k=='hex' else v.encode()
                offsets=[i for i in range(len(data)+1) if data.startswith(pat,i)]
                assert res['count']==len(offsets)
                if op=='locate': assert res['offsets']==offsets
                results.append(res)
            single.append(time.perf_counter()-t)
            t=time.perf_counter(); r=invoke('batch',idx,input=('\n'.join(lines)+'\n').encode());batch.append(time.perf_counter()-t)
            assert r.returncode==0
            assert [json.loads(row) for row in r.stdout.splitlines()]==[dict(line=i+1,**v) for i,v in enumerate(results)]
        mixed=[lines[0],'{broken',lines[3],json.dumps({'op':'trace','hex':'qq'}),lines[-1]]
        r=invoke('batch',idx,input=('\n'.join(mixed)+'\n').encode())
        results=[json.loads(row) for row in r.stdout.splitlines()]
        assert r.returncode==2 and [n['line'] for n in results]==[1,2,3,4,5] and [p['line'] for p in results if 'error' in p]==[2,4]
        print(name,'bytes',len(data),'single/batch ms (median, 6 requests)',round(1000*statistics.median(single),2),round(1000*statistics.median(batch),2),'mixed-error recovery [2,4]')
