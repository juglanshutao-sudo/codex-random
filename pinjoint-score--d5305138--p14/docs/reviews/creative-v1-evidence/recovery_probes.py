"""Actual fresh P14 defect reproduction after filesystem loss; production stays read-only."""
from pathlib import Path
import argparse,re
import copy,hashlib,json,os,platform,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3]
E=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--run-name',default='recovery-probes-01',help='Fresh child directory name; existing evidence is never overwritten.')
args=parser.parse_args()
if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',args.run_name):raise ValueError('run-name must be a simple safe directory name')
OUT=E/args.run_name
OUT.mkdir(exist_ok=False)
COMMANDS=[]
def dump(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
def run(name,args):
    args=[str(a) for a in args];t=time.monotonic()
    p=subprocess.run(args,cwd=ROOT,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'},text=True,capture_output=True)
    (OUT/(name+'.stdout.txt')).write_text(p.stdout);(OUT/(name+'.stderr.txt')).write_text(p.stderr)
    row={'name':name,'argv':args,'cwd':str(ROOT),'exit_code':p.returncode,'seconds':time.monotonic()-t};COMMANDS.append(row)
    dump(OUT/'commands.json',COMMANDS);print(name,p.returncode,flush=True)
    return p
source_recipe=ROOT/'outputs/wave/recipe.json'
source_pose=json.loads((ROOT/'outputs/wave/poses.json').read_text())[0]
audit=[]
for name,field in [('nan-residual','residual'),('nan-rotation','rotation')]:
    case=OUT/name;case.mkdir();(case/'recipe.json').write_bytes(source_recipe.read_bytes())
    pose=copy.deepcopy(source_pose)
    if field=='residual':pose['chains']['right_arm']['residual']=float('nan')
    else:pose['rotation']=float('nan')
    dump(case/'poses.json',[pose])
    p=run(name,[sys.executable,'-m','pinjoint','audit',case]);value=json.loads(p.stdout)
    audit.append({'case':name,'exit_code':p.returncode,'passed':value.get('passed'),'audit':value})
    assert p.returncode==0 and value['passed'] is True and all(value['checks'].values())
dump(OUT/'nonfinite-audit-results.json',audit)
unrelated=OUT/'foreign-directory';unrelated.mkdir()
dump(unrelated/'manifest.json',{'name':'Unrelated application','version':'1'})
payload=b'reviewer synthetic user data fixture; this is not a Pinjoint export\n'
(unrelated/'precious.txt').write_bytes(payload)
before={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in unrelated.iterdir()}
dump(OUT/'foreign-before.json',{'manifest':json.loads((unrelated/'manifest.json').read_text()),'precious_text':payload.decode(),'file_sha256':before})
p=run('foreign-manifest-overwrite',[sys.executable,'-m','pinjoint','render',source_recipe,'--out',unrelated,'--fps','1','--formats','sheet','--force'])
after={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in unrelated.iterdir()}
foreign={'exit_code':p.returncode,'before':before,'after':after,'unrelated_user_file_deleted':not (unrelated/'precious.txt').exists(),'expected':'Reject unrelated manifest before writing; preserve unrelated data.'}
dump(OUT/'foreign-directory-overwrite.json',foreign)
assert p.returncode==0 and foreign['unrelated_user_file_deleted']
dump(OUT/'environment.json',{'python':sys.version,'platform':platform.platform(),'executable':sys.executable})
dump(OUT/'summary.json',{'recovery_commit':'a5fb2bfd4ba7f92733f80edd2d6a9c3dd68c746c','reviewer':'/root/review_creative','historical_logs_reused':False,'P14-CR-001':{'reproduced':True,'cases':audit},'P14-CR-002':{'reproduced':True,**foreign}})
print('Confirmed P14-CR-001 and P14-CR-002 on restored frozen source',flush=True)
