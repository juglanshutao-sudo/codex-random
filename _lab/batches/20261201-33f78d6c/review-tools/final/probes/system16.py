import sys,os,json,resource,subprocess
from pathlib import Path
d=Path.cwd()
root=next(d.glob('*p16'))
w=d/'p16-v3-run'; w.mkdir(exist_ok=True)
src=w/'events'; out=w/'sorted'
real=(d/'p16-run/events.jsonl').read_bytes()
def parse(r):return json.loads(r)['k']
def oracle(runs,fan):
    peak=0
    while len(runs)>1:
        merged=[]
        for i in range(0,len(runs),fan):
            group=runs[i:i+fan]
            if len(group)==1:
                merged.append(group[0]);continue
            cursors=[0]*len(group)
            result=[]
            while True:
                active=[(k,g[cursors[k]]) for k,g in enumerate(group) if cursors[k]<len(g)]
                if not active:break
                peak=max(peak,sum(len(z) for _,z in active))
                k,row=min(active,key=lambda it:(parse(it[1]),it[0]))
                result.append(row);cursors[k]+=1
            merged.append(result)
        runs=merged
    return peak
def run(data,lim,other=(),inherited=0,expect=True):
    src.write_bytes(data); out.write_bytes(b'old')
    def limit():resource.setrlimit(resource.RLIMIT_NOFILE,(lim,lim))
    fds=[os.open(os.devnull,os.O_RDONLY) for i in range(inherited)]
    try:
        p=subprocess.run([sys.executable,'-B',root/'quill_sort.py',src,out,'--key','k','--type','integer','--run-records','1','--temp-dir',w,*other],capture_output=True,preexec_fn=limit,pass_fds=fds)
    finally:
        for fd in fds: os.close(fd)
    assert not any(q.name.startswith(('quill-runs-','.quill-result-')) for q in w.iterdir())
    if not expect:
        assert p.returncode==1 and out.read_bytes()==b'old';print('failure',lim,other,p.stderr.decode().strip());return
    assert p.returncode==0,p.stderr
    rows=data.splitlines(keepends=True)
    if rows and not rows[-1].endswith(b'\n'):rows[-1]+=b'\n'
    assert out.read_bytes()==b''.join(sorted(rows,key=parse))
    m=json.loads(p.stdout)
    fan=m['effective_fan_in']
    peak=oracle([[r] for r in rows],fan)
    assert m['peak_merge_head_bytes']==peak,(m,peak)
    print('NOFILE',lim,'inherited',inherited,'budget',other,'effective',fan,'peak inputs',m['peak_merge_inputs'],'logical head peak bytes',peak,'passes',m['merge_passes'])
    return m
run(real,16)
run(real,16,inherited=4)
run(real,6)
run(real,5,expect=False)
run(real,24,['--fan-in','8'])
rows=[(json.dumps(dict(k=(i*11)%6,i=i,detail='z'*(45+i%5*50)))+'\n').encode() for i in range(79)]
wide=b''.join(rows); largest=max(map(len,rows));print('largest',largest)
for n in (2,3,6,10):
    m=run(wide,16,['--merge-bytes',str(n*largest)])
    assert m['effective_fan_in']==n
run(wide,16,['--merge-bytes',str(2*largest-1)],expect=False)
