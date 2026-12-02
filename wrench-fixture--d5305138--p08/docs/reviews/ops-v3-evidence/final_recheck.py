"""Independent defect closure on a NEW Git-frozen runtime, never the live owner tree."""
from pathlib import Path
from datetime import datetime, timezone
import argparse, json, math, os, subprocess, sys, time

parser=argparse.ArgumentParser()
parser.add_argument('--runtime',required=True)
parser.add_argument('--commit',required=True)
args=parser.parse_args()
E=Path(__file__).resolve().parent; R=Path(args.runtime).resolve(); O=E/'fixed-recheck'; O.mkdir(exist_ok=True)
I=O/'installed'; records=[]

def dump(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def run(argv,expected=0,cwd=None,pythonpath=None,timeout=25):
    argv=list(map(str,argv));cwd=Path(cwd or O);env=dict(os.environ,PYTHONPATH=str(pythonpath or I),PYTHONDONTWRITEBYTECODE='1',P08_RUNTIME=str(R))
    started=datetime.now(timezone.utc).isoformat();t=time.perf_counter()
    child=subprocess.Popen(argv,cwd=cwd,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE);killed=False
    try:out,err=child.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:killed=True;child.kill();out,err=child.communicate()
    row=dict(index=len(records)+1,argv=argv,cwd=str(cwd),environment_override={k:env[k] for k in ['PYTHONPATH','PYTHONDONTWRITEBYTECODE','P08_RUNTIME']},
        started_utc=started,completed_utc=datetime.now(timezone.utc).isoformat(),wall_seconds=time.perf_counter()-t,
        exit_code=child.returncode,reviewer_killed_after_seconds=timeout if killed else None,stdout=out,stderr=err)
    records.append(row);dump(O/'commands.json',records)
    assert not killed and child.returncode==expected,row
    return row
def cli(*argv,**kw):return run([sys.executable,'-m','wrench_fixture',*argv],**kw)

run([sys.executable,'-m','pip','wheel','--no-deps','--no-index','--no-build-isolation','--wheel-dir',O/'wheels',R],pythonpath=R)
wheel,=(O/'wheels').glob('*.whl')
run([sys.executable,'-m','pip','install','--no-deps','--no-index','--no-compile','--target',I,wheel],pythonpath=R)
cli('--version')

# Property r^2 >= q > prev(r)^2 uniquely specifies the minimal upward binary64
# square root, so this does not reproduce the owner's algorithm as an oracle.
worker=r'''
from pathlib import Path
from fractions import Fraction as F
from datetime import datetime,timezone
import json,math,random,struct,sys,time
from wrench_fixture.certified import _sqrt_upper
root=Path(sys.argv[1]);rows=[];rng=random.Random(808001)
xs=[0.,math.ulp(0.),2*math.ulp(0.),sys.float_info.min,math.nextafter(sys.float_info.min,0),1e-300,1e-200,1e-100,1.,2.,1e100,1e200,sys.float_info.max]
xs += [struct.unpack('>d',struct.pack('>Q',rng.randrange(1,0x7fefffffffffffff)))[0] for _ in range(128)]
inputs=[]
for x in xs:
 q=F.from_float(x)**2;inputs.append(('exact-float-square',q,x))
 if x and math.isfinite(math.nextafter(x,math.inf)):
  y=math.nextafter(x,math.inf);inputs.append(('strict-between-adjacent-squares',(q+F.from_float(y)**2)/2,y))
inputs += [('below-minimum-positive-root',F.from_float(math.ulp(0.))**2/16,math.ulp(0.)),('irrational-sqrt-two',F(2),None),('overflowing-intermediate-square',F(10)**400,None)]
for name,q,known in inputs:
 t=time.perf_counter();r=_sqrt_upper(q);elapsed=time.perf_counter()-t
 assert math.isfinite(r) and r>=0
 assert F.from_float(r)**2>=q,(name,str(q),r)
 if r:assert F.from_float(math.nextafter(r,-math.inf))**2<q,(name,str(q),r)
 if known is not None:assert r==known,(name,r,known)
 rows.append(dict(case=name,exact_squared_value=str(q),upward_root=r,seconds=elapsed))
out=dict(reviewer='/root/review_ops',checks=len(rows),max_call_seconds=max(x['seconds'] for x in rows),
 completed_utc=datetime.now(timezone.utc).isoformat(),definition='r^2 >= q and previous finite float squared < q',outcome='pass',rows=rows)
(root/'sqrt-properties.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k!='rows'},indent=2))
'''
(O/'sqrt_properties_worker.py').write_text(worker)
run([sys.executable,O/'sqrt_properties_worker.py',O],timeout=10)

inputs=[E/f'tiny-cap-{power}.json' for power in [100,200,300]]
raw=json.loads(inputs[0].read_text());raw['name']='Minimum positive binary64 cap';raw['contacts'][0]['normal_cap']=math.ulp(0.)
dump(O/'tiny-min-subnormal.json',raw);inputs.append(O/'tiny-min-subnormal.json')
for index,inp in enumerate(inputs):
    out=O/f'original-input-{index}'
    cli('refine',inp,'--budget',1,'--tolerance',0,'--no-render','--out',out,expected=3,timeout=5)
    r=json.loads((out/'certificate.json').read_text());assert r['status']=='budget_exhausted' and r['query_count']==1 and r['hausdorff_upper_n']>0
    run([sys.executable,'-S','-m','wrench_fixture.replay',out/'design.resolved.json',out/'certificate.json'])

for label,inp in [('tiny',inputs[1]),('subnormal',inputs[-1])]:
    out=O/('render-'+label)
    cli('refine',inp,'--budget',1,'--tolerance',0,'--out',out,expected=3,timeout=8)
    r=json.loads((out/'certificate.json').read_text());assert r['status']=='budget_exhausted' and r['hausdorff_upper_n']>0
    run([sys.executable,'-S','-m','wrench_fixture.replay',out/'design.resolved.json',out/'certificate.json'])
    cli('refine',inp,'--budget',8,'--tolerance',0,'--no-render','--out',O/('complete-'+label),timeout=8)
    assert json.loads((O/('complete-'+label)/'certificate.json').read_text())['status']=='target_met'

run([sys.executable,'-m','unittest','discover','-s','tests','-v'],cwd=R,pythonpath=R,timeout=40)

# New execution of the independent 69-case oracle under the changed source.
oracle=O/'independent-oracle';oracle.mkdir(exist_ok=True)
code='from pathlib import Path; import exact_oracle as o; o.E=Path('+repr(str(oracle))+'); o.run()'
run([sys.executable,'-c',code],pythonpath=str(E)+os.pathsep+str(R),timeout=25)
# exact_oracle resolves source via the recorded task-specific P08_RUNTIME variable.
# Its output directory is changed here to keep the initial evidence intact.

summary=dict(reviewer='/root/review_ops',implementation_participation=False,source_commit=args.commit,
    source_runtime=str(R),commands=len(records),sqrt_properties=json.loads((O/'sqrt-properties.json').read_text())['checks'],
    original_inputs_complete=True,default_render_commands_complete=True,minimum_subnormal_complete=True,
    new_independent_oracle=json.loads((oracle/'exact-oracle-summary.json').read_text()),
    visual_artist_review_pending=True,outcome='pass_pending_visual')
dump(O/'summary.json',summary);print(json.dumps(summary,indent=2))
