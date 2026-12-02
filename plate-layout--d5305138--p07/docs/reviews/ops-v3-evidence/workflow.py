"""Fresh P07 installation, CLI, replay, export and adversarial review."""
from pathlib import Path
from datetime import datetime,timezone
import json,sys,os,subprocess,hashlib,shutil,copy,time,importlib.util
from oracle import inspect,geometry,check_plan
from plate_layout.core import Problem,normalize_spec
from plate_layout.feasibility import initialize

E=Path(__file__).resolve().parent;P=E.parents[2]
commands=[]
def utc():return datetime.now(timezone.utc).isoformat()
def cmd(argv,expected=0,cwd=None,installed=False):
    env=None
    if installed:env=dict(os.environ,PYTHONPATH=str(E/'installed'))
    start=utc();p=subprocess.run([str(x) for x in argv],cwd=cwd or E,capture_output=True,text=True,timeout=180,env=env)
    r=dict(argv=[str(x) for x in argv],cwd=str(cwd or E),started=start,ended=utc(),exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr)
    if installed:r['environment_override']={'PYTHONPATH':str(E/'installed')}
    commands.append(r);(E/'commands.json').write_text(json.dumps(commands,ensure_ascii=False,indent=2)+'\n')
    assert p.returncode==expected,r
    return p.stdout
def cli(*args,expected=0):return cmd([sys.executable,'-m','plate_layout',*args],expected,installed=True)
def load(path):return json.loads(Path(path).read_text())
def save(path,obj):Path(path).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def h(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

# Original findings are rechecked with actual trigger writes in isolated review copies.
script=P/'scripts/source_manifest.py'
cmd([sys.executable,script,'--check'])
before=load(P/'evidence/source-manifest-current.json')
historical_hash=h(P/'evidence/source-manifest.json')
(E/'new-independent-review-trigger.md').write_text('New independent review, deliberately excluded from production manifest.\n')
cmd([sys.executable,script,'--check'])
copyroot=E/'manifest-trigger-copy';copyroot.mkdir(exist_ok=True)
for row in before['files']:
    target=copyroot/row['path'];target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(P/row['path'],target)
cmd([sys.executable,script,'--root',copyroot,'--out',copyroot/'current.json'])
baseline=h(copyroot/'current.json')
(copyroot/'docs/reviews').mkdir(parents=True,exist_ok=True)
(copyroot/'docs/reviews/added-review.md').write_text('A later independent review.\n')
save(copyroot/'project.json',{'status':'later-status','category':'C'})
cmd([sys.executable,script,'--root',copyroot,'--out',copyroot/'current.json','--check'])
assert h(copyroot/'current.json')==baseline and h(P/'evidence/source-manifest.json')==historical_hash
assert load(P/'project.json')['category']=='C'
save(E/'finding-rechecks.json',[
 dict(finding_id='P07-OPS-001',severity='Minor',status='closed',observed='Default stable production source check passes before/after new review; isolated real review and mutable metadata additions leave the same source manifest. Historical schema-1 bytes preserved.',source_manifest_sha256=before['source_tree_sha256']),
 dict(finding_id='P07-OPS-002',severity='Minor',status='closed',observed='Actual project.json category is exactly C.')])

# Build an actual wheel/install from a source copy to avoid creating build files in production.
src=E/'install-source';src.mkdir(exist_ok=True)
shutil.copytree(P/'plate_layout',src/'plate_layout',ignore=shutil.ignore_patterns('__pycache__'),dirs_exist_ok=True)
for name in ('pyproject.toml','README.md','LICENSE'):shutil.copyfile(P/name,src/name)
cmd([sys.executable,'-m','pip','install','--no-index','--no-deps','--no-build-isolation','--target',E/'installed',src])
cli('--version')
cmd([E/'installed/bin/plate-ledger','--version'],installed=True)
cli('template','--format','custom','--rows','4','--columns','6','--out',E/'editable.json')
spec=load(E/'editable.json');spec['name']='独立复验 · 固定样本';spec['reserved']=['B1'];spec['fixed_samples']=[dict(sample_id='Vehicle-01',technical_replicate=2,well='C3')]
save(E/'edited.json',spec)
cli('explain',E/'edited.json')

outputs=[]
def plan(name,input,seed=7,candidates=2,iterations=1000,formats='csv,svg,pdf',extra=()):
    out=E/name
    cli('plan',input,'--seed',str(seed),'--candidates',str(candidates),'--iterations',str(iterations),'--formats',formats,'--out',out,*extra)
    doc=load(out/'plan.json');checks=check_plan(doc)
    cli('validate',out/'plan.json','--csv',out/'wells.csv')
    for row in load(out/'exports.json')['files']:assert h(out/row['name'])==row['sha256']
    outputs.append(dict(name=name,plan_sha256=doc['plan_sha256'],independent_checks=checks,settings=doc['result']['settings'],initializations=[c.get('initialization') for c in doc['result']['candidates']]))
    return doc

edited=plan('edited',E/'edited.json',seed=191)
strict_runs=[]
for size in (96,384):
    for seed in range(3):
        name=f'strict-{size}-s{seed}'
        doc=plan(name,P/f'examples/v3/strict-{size}.json',seed=seed,iterations=10000,formats='csv,svg,pdf' if seed==0 else 'csv')
        assert all(c['initialization']['status']=='feasible' and c['initialization']['method']=='bipartite_components' for c in doc['result']['candidates'])
        failure=E/f'random-{size}-s{seed}.json'
        cli('plan',P/f'examples/v3/strict-{size}.json','--seed',str(seed),'--candidates','2','--iterations','10000','--initializer','random',
            '--formats','csv','--failure-report',failure,'--out',E/f'random-{size}-s{seed}',expected=2)
        fail=load(failure);assert fail['status']=='search_exhausted'
        strict_runs.append(dict(size=size,seed=seed,hybrid_objective=doc['result']['metrics']['objective'],hybrid_extra_initialization=[c['initialization'] for c in doc['result']['candidates']],random_failure=fail))

holes=plan('holes-96',P/'examples/v3/holes-96.json',seed=7,iterations=5000)
multi=plan('multicolor',P/'examples/v3/multicolor-24.json',seed=5,iterations=1000,extra=('--initializer','csp'))
mixed=plan('mixed',P/'examples/v3/mixed-24.json',seed=31,iterations=1000)
unicode=plan('unicode',P/'examples/unicode-6.json',seed=42)
empty=plan('empty',P/'examples/empty-6.json',seed=42)
assert empty['result']['metrics']['row_association']['cramers_v'] is None
original=plan('original-384',P/'examples/screen-384.json',seed=384,candidates=6,iterations=30000,formats='csv,svg')
historical=load(P/'examples/output-384/plan.json');check_plan(historical)
assert original['result']['metrics']['objective']>historical['result']['metrics']['objective']
assert original['result']==load(P/'examples/v3-refinement/output-original-384/plan.json')['result']
save(E/'old-soft-objective-regression.json',dict(current=original['result']['metrics']['objective'],historical=historical['result']['metrics']['objective'],same_seed=384,
     same_soft_settings=dict(candidates=6,iterations=30000),different_total_work=True,note='V3 adds separately measured initializer work. Soft quality is worse in this retained case.'))

# Reopen all main formatted outputs in new processes; check every exported byte.
reopened_files=0
for name in ('edited','strict-96-s0','strict-384-s0','holes-96','unicode','empty'):
    out=E/name;reopen=E/(name+'-reopened')
    cli('export',out/'plan.json','--out',reopen)
    for path in out.iterdir():
        if path.is_file():assert path.read_bytes()==(reopen/path.name).read_bytes(),(name,path.name)
        reopened_files+=1
cli('export',E/'unicode/plan.json','--out',E/'column-order','--csv-order','column','--formats','csv')
cli('validate',E/'column-order/plan.json','--csv',E/'column-order/wells.csv')
cli('compare',E/'edited/plan.json',E/'holes-96/plan.json','--out',E/'compare.csv')
cli('select',E/'edited/plan.json','--candidate','1','--reason','Independent recorded choice','--out',E/'selected')
selected=load(E/'selected/plan.json');check_plan(selected)
assert selected['result']['selection_policy']=='manual_candidate' and selected['result']['parent_plan_sha256']==edited['plan_sha256']
cli('export',P/'examples/output-unicode/plan.json','--out',E/'legacy-v1')
cli('validate',E/'legacy-v1/plan.json','--csv',E/'legacy-v1/wells.csv')
cli('export',P/'examples/v3/output-strict-96/plan.json','--out',E/'legacy-primary')
cli('validate',E/'legacy-primary/plan.json','--csv',E/'legacy-primary/wells.csv')

existing={p.name:p.read_bytes() for p in (E/'edited').iterdir() if p.is_file()}
cli('plan',E/'edited.json','--seed','191','--candidates','2','--iterations','1000','--out',E/'edited',expected=2)
assert existing=={p.name:p.read_bytes() for p in (E/'edited').iterdir() if p.is_file()}
(E/'edited/notes.txt').write_text('Keep my human notes.\n')
cli('export',E/'edited/plan.json','--out',E/'edited','--formats','csv','--force')
assert (E/'edited/notes.txt').read_text()=='Keep my human notes.\n' and not (E/'edited/plate.svg').exists()
invalid=copy.deepcopy(spec);invalid['fixed_samples'][0]['well']='B1';save(E/'invalid-fixed.json',invalid)
cli('plan',E/'invalid-fixed.json','--out',E/'invalid-output',expected=2);assert not (E/'invalid-output').exists()
(E/'duplicate-key.json').write_text('{"name":"one","name":"two"}')
cli('explain',E/'duplicate-key.json',expected=2)
for name,extra in [('zero-nodes',['--feasibility-nodes','0']),('zero-work',['--feasibility-work','0'])]:
    cli('plan',P/'examples/v3/strict-96.json','--candidates','1','--iterations','0',*extra,'--out',E/name,'--failure-report',E/(name+'.json'),expected=2)
    failure=load(E/(name+'.json'));assert failure['status']=='search_exhausted' and failure['details'][0]['initialization']['status']=='unknown'
for fixture in ('infeasible-parity-10','infeasible-counts-25'):
    cli('plan',P/f'examples/v3/{fixture}.json','--out',E/fixture,'--failure-report',E/(fixture+'.json'),expected=2)
    assert load(E/(fixture+'.json'))['status']=='proven_infeasible'

# Rehash attacks so digest checks alone cannot explain rejection.
attacks=[]
def attack(name,mutate):
    forged=copy.deepcopy(holes);mutate(forged)
    body={k:v for k,v in forged.items() if k!='plan_sha256'}
    forged['plan_sha256']=hashlib.sha256(json.dumps(body,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    path=E/('tampered-'+name+'.json');save(path,forged)
    raw=cli('validate',path,expected=3);report=json.loads(raw);assert not report['valid']
    attacks.append(dict(name=name,errors=report['errors']))
attack('initial-duplicate',lambda d:d['result']['candidates'][0]['initial_layout'].__setitem__(13,d['result']['candidates'][0]['initial_layout'][14]))
attack('initial-score',lambda d:d['result']['candidates'][0].__setitem__('initial_objective',1234))
attack('work-counter',lambda d:d['result']['candidates'][0]['initialization'].__setitem__('work',0))
attack('work-model',lambda d:d['result']['candidates'][0]['initialization'].__setitem__('work_model','domain-scan-v1'))
attack('objective',lambda d:d['result']['metrics'].__setitem__('objective',0))
forged_csv=(E/'holes-96/wells.csv').read_text().replace('U0001','U9999')
(E/'tampered-wells.csv').write_text(forged_csv)
cli('validate',E/'holes-96/plan.json','--csv',E/'tampered-wells.csv',expected=3)
save(E/'tamper-checks.json',attacks)

# Known feasible 384 four-color input exposes the declared general-search limit.
stress=dict(name='Reviewer four-color stress',plate=dict(rows=16,columns=24),samples=[dict(sample_id=g,treatment=g,biological_replicate='1',technical_replicates=96) for g in 'ABCD'],
            constraints=dict(no_adjacent_treatment=True,max_treatment_per_row=6,max_treatment_per_column=4))
units=geometry(stress)[4];buckets={g:[i for i,u in enumerate(units) if u['treatment']==g] for g in 'ABCD'}
witness=[buckets['ABCD'[(r+c)%4]].pop() for r in range(16) for c in range(24)]
assert inspect(stress,witness)['valid']
stress_results=[]
for seed in range(3):
    start=time.perf_counter();out=initialize(Problem(normalize_spec(stress)),seed,20000,5000000)
    assert out['status']!='infeasible'
    if out['status']=='feasible':assert inspect(stress,out['layout'])['valid']
    stress_results.append(dict(seed=seed,elapsed_seconds=time.perf_counter()-start,result=out))
save(E/'four-color-stress.json',dict(input=stress,independent_latin_witness=witness,witness_metrics=inspect(stress,witness),runs=stress_results))

cmd([sys.executable,'-m','unittest','discover','-s','tests','-v'],cwd=P)
cmd([sys.executable,script,'--check'])

# Render actual newly exported PDFs, all pages of three representative bundles.
rendered=E/'rendered';rendered.mkdir(exist_ok=True)
from PIL import Image,ImageOps,ImageDraw
for name in ('strict-384-s0','holes-96','unicode'):
    pdf=E/name/'plate-atlas.pdf'
    info=cmd(['pdfinfo',pdf]);(rendered/(name+'-pdfinfo.txt')).write_text(info)
    cmd(['pdftoppm','-r','90','-png',pdf,rendered/name])
    pages=sorted(rendered.glob(name+'-*.png'))
    for start in range(0,len(pages),6):
        chosen=pages[start:start+6];sheet=Image.new('RGB',(1260,3*465),'#dfe4e7');draw=ImageDraw.Draw(sheet)
        for j,path in enumerate(chosen):
            image=Image.open(path).convert('RGB');image.thumbnail((610,432));x=10+(j%2)*630;y=22+(j//2)*465
            sheet.paste(image,(x,y));draw.text((x,y-16),path.name,fill='#192e37')
        sheet.save(rendered/f'{name}-contact-{start//6+1}.jpg',quality=88)
cmd(['inkscape',E/'holes-96/plate.svg','--export-type=png','--export-filename='+str(rendered/'holes-svg.png')])
summary=dict(completed_utc=utc(),reviewer='/root/review_ops',implementation_participation=False,command_count=len(commands),
             installed_cli_invocations=sum('-m' in r['argv'] and 'plate_layout' in r['argv'] for r in commands),
             independently_checked_bundles=len(outputs),reopened_files_equal=reopened_files,rehash_attacks=len(attacks),
             checkerboard_matrix=strict_runs,outputs=outputs,old_findings_closed=['P07-OPS-001','P07-OPS-002'],
             full_visual_inspection_pending=True,outcome='computational_checks_pass')
save(E/'workflow-summary.json',summary)
print(json.dumps({k:v for k,v in summary.items() if k not in ('checkerboard_matrix','outputs')},indent=2))
