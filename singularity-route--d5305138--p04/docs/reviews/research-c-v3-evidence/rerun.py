from pathlib import Path
import subprocess,sys,json,os,time,hashlib
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[2]
commands=[]
environment={**os.environ,'OPENBLAS_NUM_THREADS':'1'}
jobs=[('tests',['-m','unittest','discover','-s','tests','-v']),('study',['-m','singularity_route','study','--out',str(HERE/'study')]),
      ('escape',['-m','singularity_route','escape-study','--out',str(HERE/'escape')]),
      ('escape-cli',['-m','singularity_route','track',str(HERE/'escape/known/arm.json'),str(HERE/'escape/known/path.csv'),
                     '--method','adaptive-dls','--amplitude','.025','--threshold','.05','--policy',str(HERE/'escape/poll.json'),'--out',str(HERE/'escape-cli'),'--mp4'])]
for name,args in jobs:
    argv=[sys.executable]+args; start=time.time()
    r=subprocess.run(argv,cwd=PROJECT,env=environment,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (HERE/(name+'.log')).write_text(r.stdout)
    commands.append({'argv':argv,'cwd':str(PROJECT),'env':{'OPENBLAS_NUM_THREADS':'1'},'exit_code':r.returncode,'seconds':time.time()-start,'log':name+'.log'})
    (HERE/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    print(name,r.returncode,flush=True)
    if r.returncode: raise SystemExit(r.returncode)
checks=[]
for directory in ('study','escape','escape-cli'):
    for new in sorted((HERE/directory).rglob('*')):
        if new.suffix not in ('.json','.csv','.jsonl'): continue
        old=PROJECT/'evidence'/directory/new.relative_to(HERE/directory)
        checks.append({'file':str(new.relative_to(HERE)),'equal':new.read_bytes()==old.read_bytes(),'new_sha256':hashlib.sha256(new.read_bytes()).hexdigest(),'committed_sha256':hashlib.sha256(old.read_bytes()).hexdigest()})
(HERE/'artifact-comparison.json').write_text(json.dumps(checks,indent=2)+'\n')
print('equal_numeric_files',sum(c['equal'] for c in checks),'of',len(checks),flush=True)
assert all(c['equal'] for c in checks)
