"""Reviewer C's actual command runner. Writes only this evidence directory."""
from pathlib import Path
import subprocess,sys,json,hashlib,time

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[2]
commands=[]
def run(args,name):
    start=time.time()
    result=subprocess.run(args,cwd=PROJECT,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (HERE/(name+'.log')).write_text(result.stdout)
    commands.append({'argv':args,'cwd':str(PROJECT),'exit_code':result.returncode,'seconds':time.time()-start,'log':name+'.log'})
    (HERE/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    print(name,result.returncode,flush=True)
    if result.returncode: raise SystemExit(result.returncode)

run([sys.executable,'-m','unittest','discover','-s','tests','-v'],'tests')
run([sys.executable,'-m','bridge_ratio','study','protocol.json','--out',str(HERE/'study')],'full-study')
for config in sorted((PROJECT/'evidence/calibration').glob('*/input.json')):
    run([sys.executable,'-m','bridge_ratio','calibration',str(config),'--out',str(HERE/'calibration'/config.parent.name)],'calibration-'+config.parent.name)
comparisons=[]
for root,original in [(HERE/'study',PROJECT/'evidence/study'),(HERE/'calibration',PROJECT/'evidence/calibration')]:
    for path in sorted(root.rglob('*')):
        if path.is_file() and path.suffix in ('.json','.csv'):
            old=original/path.relative_to(root)
            sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
            comparisons.append({'file':str(path.relative_to(HERE)),'sha256':sha(path),'committed_sha256':sha(old),'equal':path.read_bytes()==old.read_bytes()})
(HERE/'artifact-comparison.json').write_text(json.dumps(comparisons,indent=2)+'\n')
assert all(x['equal'] for x in comparisons)
print('identical_numeric_files',len(comparisons),flush=True)
