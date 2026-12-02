#!/usr/bin/env python3
"""Fresh, bounded release-entry checks; all emitted files are audit-owned."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--label', default='entry-smoke-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
args=parser.parse_args()
if Path(args.label).name != args.label:
    raise SystemExit('label must be a single directory name')
OUT=HERE/'preflight-cb1977'/args.label
OUT.mkdir(exist_ok=False)
for d in ['tmp','mpl','pycache','outputs']:(OUT/d).mkdir(exist_ok=True)
manifest=json.loads((HERE/'preflight-cb1977/source-manifests.json').read_text())
selected=json.loads((ROOT/'_lab/batches/20261202-d5305138/selected.json').read_text())
by_slot={r['slot']:r for r in selected}
def verify():
    checked=0
    for project in manifest:
        for f in project['files']:
            path=ROOT/project['project']/f['path']
            assert path.is_file(),str(path)
            assert hashlib.sha256(path.read_bytes()).hexdigest()==f['sha256'],str(path)
            checked+=1
    return checked
before=verify()
env=os.environ.copy()
env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONPATH='',TMPDIR=str(OUT/'tmp'),
           MPLCONFIGDIR=str(OUT/'mpl'),OPENBLAS_NUM_THREADS='1')
prefix=[sys.executable,'-B','-X',f'pycache_prefix={OUT / "pycache"}']
modules=['bridge_ratio','sqrt_observer','constraint_rig','singularity_route',None,None,
         'plate_layout','wrench_fixture','window_courier','borrow_lens','boundary_vault',
         'history_witness','shutterwatch','pinjoint','interlock_forge','tidal']
commands=[]
for i,module in enumerate(modules,1):
    slot=f'P{i:02d}'
    command=prefix+(['-m',module] if module else ['desk.py' if i==5 else 'cli.py'])+['--help']
    commands.append((slot,f'{slot}-help',command,0))
def run(item):
    slot,name,command,expected=item
    cwd=ROOT/by_slot[slot]['path']
    start=datetime.datetime.now(datetime.timezone.utc).isoformat();t=time.monotonic()
    process=subprocess.run(command,cwd=cwd,env=env,capture_output=True,text=True,timeout=30)
    (OUT/(name+'.stdout.txt')).write_text(process.stdout)
    (OUT/(name+'.stderr.txt')).write_text(process.stderr)
    return {'slot':slot,'name':name,'command':command,'cwd':str(cwd),'started_at_utc':start,
            'elapsed_seconds':time.monotonic()-t,'expected_exit':expected,'exit_code':process.returncode,
            'passed':process.returncode==expected,'stdout':name+'.stdout.txt','stderr':name+'.stderr.txt'}
with ThreadPoolExecutor(max_workers=3) as executor:
    records=list(executor.map(run,commands))
records.append(run(('P05','P05-whole-kit-workflow',prefix+['examples/planning.py'],0)))
dest=OUT/'outputs/roster-ten-day'
records.append(run(('P06','P06-ten-day',prefix+['cli.py','solve','examples/ten-day-repair.json',str(dest),'--nodes','12000'],0)))
records.append(run(('P06','P06-reopen-verify',prefix+['cli.py','verify',str(dest/'session.json'),str(dest/'result.json')],0)))
after=verify()
result={'auditor':'/root/release_audit','fixed_source_commit':'cb1977c644db69e08d3b51a6bfe82b93224fc299',
        'source_bytes_verified_before_and_after':True,'production_files_each_pass':before,
        'checked_after':after,'commands':records,'all_expected_exits':all(r['passed'] for r in records),
        'scope':'16 source-tree CLI help entries and two bounded actual workflows; no fresh wheel install or full algorithm review claimed',
        'completed_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
(OUT/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='commands'},indent=2))
for r in records:print(r['name'],r['exit_code'],r['passed'])
