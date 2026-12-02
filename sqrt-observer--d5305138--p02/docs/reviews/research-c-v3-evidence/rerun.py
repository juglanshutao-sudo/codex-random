from pathlib import Path
import subprocess,sys,json,os,time,hashlib,csv,gzip
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[2]
commands=[]
environment={**os.environ,'OPENBLAS_NUM_THREADS':'1'}
for name,args in [('tests',['-m','unittest','discover','-s','tests','-v']),('study',['-m','sqrt_observer','study','--out',str(HERE/'study')]),('attribution',['-m','sqrt_observer','attribution','--out',str(HERE/'attribution')])]:
    argv=[sys.executable]+args; start=time.time()
    p=subprocess.run(argv,cwd=PROJECT,env=environment,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (HERE/(name+'.log')).write_text(p.stdout)
    commands.append({'argv':argv,'cwd':str(PROJECT),'env':{'OPENBLAS_NUM_THREADS':'1'},'exit_code':p.returncode,'seconds':time.time()-start,'log':name+'.log'})
    (HERE/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    print(name,p.returncode,flush=True)
    if p.returncode: raise SystemExit(p.returncode)
checks=[]
for directory in ('study','attribution'):
    for new in sorted((HERE/directory).iterdir()):
        if new.suffix=='.png': continue
        old=PROJECT/'evidence'/directory/new.name
        if new.suffix=='.gz':
            a,b=gzip.decompress(new.read_bytes()),gzip.decompress(old.read_bytes())
        elif new.suffix=='.json':
            a,b=json.loads(new.read_text()),json.loads(old.read_text())
            if directory=='study' and new.name=='cases.json':
                a=[{k:v for k,v in r.items() if k!='cpu_ns'} for r in a]
                b=[{k:v for k,v in r.items() if k!='cpu_ns'} for r in b]
        else: a,b=new.read_bytes(),old.read_bytes()
        checks.append({'file':f'{directory}/{new.name}','equal_numeric_content':a==b,'new_sha256':hashlib.sha256(new.read_bytes()).hexdigest(),'old_sha256':hashlib.sha256(old.read_bytes()).hexdigest(),'exclusion':'cpu_ns only; gzip header ignored' if directory=='study' else None})
(HERE/'artifact-comparison.json').write_text(json.dumps(checks,indent=2)+'\n')
print('equal_numeric',sum(r['equal_numeric_content'] for r in checks),'of',len(checks),flush=True)
assert all(r['equal_numeric_content'] for r in checks)
