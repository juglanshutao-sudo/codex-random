"""Reviewer independently materializes ONLY canonical Git blobs, no workspace caches."""
from pathlib import Path
import hashlib,json,subprocess,sys,time,datetime
E=Path(__file__).resolve().parent;PROJECT=E.parents[2];REPO=PROJECT.parent
m=json.loads((E/'source-payload.json').read_text());out=E/'clean-checkout';out.mkdir(exist_ok=False)
start=time.monotonic();now=datetime.datetime.now(datetime.timezone.utc).isoformat();files=[]
for f in m['files']:
    argv=['git','show',m['commit']+':'+m['project']+'/'+f['path']]
    p=subprocess.run(argv,cwd=REPO,capture_output=True);assert p.returncode==0,p.stderr
    assert len(p.stdout)==f['bytes'] and hashlib.sha256(p.stdout).hexdigest()==f['sha256']
    target=out/f['path'];target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(p.stdout)
    if f['mode']=='100755':target.chmod(0o755)
    files.append({'path':f['path'],'bytes':f['bytes'],'sha256':f['sha256'],'git_show_exit':p.returncode})
pairs=list((out/'outputs/v3/checkpoints').glob('pair-*.npz'));assert pairs==[]
result={'reviewer':'/root/review_creative','commit':m['commit'],'source_sha256':m['source_sha256'],'started_at_utc':now,'seconds':time.monotonic()-start,'files':files,'initial_raw_pair_npz':[],'tracked_original_master_npz':[str(x.relative_to(out)) for x in (out/'outputs/master/checkpoints').glob('*.npz')],'method':'git show exact pinned-commit canonical production files; all byte lengths/SHA256 independently verified; never read workspace raw NPZ caches'}
(E/'clean-checkout-preparation.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='files'},indent=2));print('files',len(files))
