from pathlib import Path
import json,random,subprocess,tempfile,sys,time
project=next(Path(__file__).parent.glob("watermark-works*"))
def run(name,*args):
    r=subprocess.run([sys.executable,"-B",str(project/name),*map(str,args)],capture_output=True)
    assert r.returncode==0,r.stderr
    return r.stdout
def ev(t,k,v): return dict(op="event",time=t,key=k,value=v)
def wm(t): return dict(op="watermark",time=t)
rng=random.Random(34487)
rows=[ev(1000+i%51,f"k{i:04d}",rng.randint(-12,12)) for i in range(800)]
rows.extend(wm(i//2) for i in range(1200))
rows.extend([wm(1010),ev(1005,'k0001',90),ev(1000,'new-grace',1),wm(1010),wm(1020),ev(1003,'k0001',5),wm(2000)])
with tempfile.TemporaryDirectory() as td:
    td=Path(td);log=td/"source"
    log.write_text(''.join(json.dumps(r)+'\n' for r in rows))
    start=time.perf_counter(); online=run("works.py",log); cost=time.perf_counter()-start
    ref=run("oracle.py",log)
    assert online==ref
    for i in [799,900,2000,2001,2003,2006]:
        first=run("works.py",log,"--through",i,"--save",td/"s")
        rest=run("works.py",log,"--resume",td/"s")
        assert first+rest==online
    print(f"{len(rows)} operations, {len(online.splitlines())} output rows, six splits matched oracle; whole CLI {cost:.3f} s")
