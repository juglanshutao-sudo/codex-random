"""Independent V3 review, /root/review_creative; writes only beside this file."""
from pathlib import Path
import copy, datetime, hashlib, json, math, os, platform, shutil, subprocess, sys, time, zipfile

E=Path(__file__).resolve().parent
ROOT=E.parents[2]
sys.path.insert(0,str(ROOT))
RUN=E/'run-03';RUN.mkdir(exist_ok=False)
(RUN/'tmp').mkdir()
ENV={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','TMPDIR':str(RUN/'tmp'),'PYTHONPATH':str(ROOT)}
COMMANDS=[];RESULT={}
def dump(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=True)+'\n')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def inventory(p):
    return {str(f.relative_to(p)):('symlink:'+os.readlink(f) if f.is_symlink() else digest(f) if f.is_file() else 'directory') for f in sorted(p.rglob('*'))}
def run(name,args,expected=0,cwd=ROOT):
    argv=[str(x) for x in args];t=time.monotonic();now=datetime.datetime.now(datetime.timezone.utc).isoformat()
    p=subprocess.run(argv,cwd=cwd,env=ENV,capture_output=True,text=True)
    (RUN/(name+'.stdout.txt')).write_text(p.stdout);(RUN/(name+'.stderr.txt')).write_text(p.stderr)
    row={'name':name,'argv':argv,'cwd':str(cwd),'started_at_utc':now,'seconds':time.monotonic()-t,'exit_code':p.returncode}
    COMMANDS.append(row);dump(RUN/'commands.json',COMMANDS);print(name,p.returncode,round(row['seconds'],3),flush=True)
    assert p.returncode in (expected if isinstance(expected,tuple) else (expected,)),(name,p.stderr[-3000:],p.stdout[-1000:])
    return p
def cli(name,*args,expected=0):return run(name,[sys.executable,'-m','pinjoint',*args],expected)
def checkpoint():dump(RUN/'result.json',RESULT)
dump(RUN/'environment.json',{'python':sys.version,'platform':platform.platform(),'reviewer':'/root/review_creative','implementation_participation':False})

# Exact original inputs, followed by numeric/schema and finite-geometry neighbours.
recipe=ROOT/'outputs/wave/recipe.json';pose=json.loads((ROOT/'outputs/wave/poses.json').read_text())[0]
cases={
 'nan-residual':lambda f:f['chains']['right_arm'].__setitem__('residual',float('nan')),
 'nan-rotation':lambda f:f.__setitem__('rotation',float('nan')),
 'infinity-point':lambda f:f['chains']['right_arm']['points'][1].__setitem__(0,float('inf')),
 'boolean-residual':lambda f:f['chains']['right_arm'].__setitem__('residual',True),
 'missing-rotation':lambda f:f.pop('rotation'),
 'finite-displaced-joint':lambda f:f['chains']['right_arm']['points'][1].__setitem__(0,f['chains']['right_arm']['points'][1][0]+.3),
 'valid-pose':lambda f:None,
}
audit_results={}
for name,mutate in cases.items():
    case=RUN/name;case.mkdir();shutil.copyfile(recipe,case/'recipe.json');f=copy.deepcopy(pose);mutate(f);dump(case/'poses.json',[f])
    p=cli('audit-'+name,'audit',case,expected=0 if name=='valid-pose' else (1,2))
    value=json.loads(p.stdout) if p.stdout.strip().startswith('{') else None
    if value is not None:assert value['passed']==(name=='valid-pose')
    audit_results[name]={'exit_code':p.returncode,'passed':value.get('passed') if value else None,'stderr':p.stderr.strip()}
RESULT['P14-CR-001']={'status':'closed','original_triggers':['nan-residual','nan-rotation'],'cases':audit_results};checkpoint()

# Exact original unrelated manifest+precious fixture: rejection must preserve all bytes.
foreign=RUN/'foreign-directory';foreign.mkdir();dump(foreign/'manifest.json',{'name':'Unrelated application','version':'1'})
(foreign/'precious.txt').write_bytes(b'reviewer synthetic user data fixture; this is not a Pinjoint export\n')
before=inventory(foreign);p=cli('foreign-original','render',recipe,'--out',foreign,'--fps',1,'--formats','sheet','--force',expected=2)
assert before==inventory(foreign)
force_results={'original_foreign_manifest':{'exit_code':p.returncode,'before':before,'after':inventory(foreign)}}
owned=RUN/'owned';cli('owned-export','render',recipe,'--out',owned,'--fps',1,'--formats','sheet')
cli('owned-force-valid','render',recipe,'--out',owned,'--fps',2,'--formats','sheet','--force')
assert json.loads((owned/'manifest.json').read_text())['frame_count']==10
for name in ['foreign-file','foreign-dir','modified-owned-file','symlink-entry','unsafe-path']:
    case=RUN/name;shutil.copytree(owned,case)
    if name=='foreign-file':(case/'precious.txt').write_text('must survive\n')
    if name=='foreign-dir':(case/'empty-personal-dir').mkdir()
    if name=='modified-owned-file':(case/'audit.json').write_text('{}\n')
    if name=='symlink-entry':(case/'personal-link').symlink_to(foreign/'precious.txt')
    if name=='unsafe-path':
        m=json.loads((case/'manifest.json').read_text());m['files']['../foreign-directory/precious.txt']={'bytes':(foreign/'precious.txt').stat().st_size,'sha256':digest(foreign/'precious.txt')};dump(case/'manifest.json',m)
    before=inventory(case);p=cli('force-'+name,'render',recipe,'--out',case,'--fps',1,'--formats','sheet','--force',expected=2)
    assert before==inventory(case);force_results[name]={'exit_code':p.returncode,'unchanged':True,'inventory':before}
RESULT['P14-CR-002']={'status':'closed','valid_owned_force_passed':True,'cases':force_results};checkpoint()

# New saved authoring workflow, including independently chosen edit, timing and blend.
w=RUN/'workflow';w.mkdir()
cli('clip-walk','clip','examples/step.json','--end',6,'--tracks','root','rotation','left_leg','right_leg','--out',w/'walk.json')
cli('clip-wave','clip','examples/wave.json','--end',5,'--tracks','left_arm','right_arm','--out',w/'wave.json')
cli('edit-wave','clip-key',w/'wave.json','--track','right_arm','--time',2.5,'--value',.88,.40,'--curve','smoother','--out',w/'wave-edit.json')
cli('init-plan','compose-init','examples/v3/visitor-rig.json','--duration',9,'--title','Reviewer: visitor returns a greeting','--out',w/'plan.json')
cli('layer-walk','layer',w/'plan.json','--name','travel','--clip',w/'walk.json','--at',0,'--duration',4,'--contacts','import','--hold','--out',w/'plan.json','--force')
cli('layer-wave','layer',w/'plan.json','--name','greeting','--clip',w/'wave-edit.json','--at',.5,'--duration',3,'--weight',.8,'--fade-in',.25,'--fade-out',.35,'--out',w/'plan.json','--force')
cli('layer-add','layer',w/'plan.json','--name','echo','--clip',w/'wave-edit.json','--at',4.25,'--duration',3.5,'--weight',.18,'--mode','additive','--fade-in',.5,'--fade-out',.5,'--out',w/'plan.json','--force')
cli('compose','compose',w/'plan.json','--out',w/'score.json','--report',w/'composition-report.json')
cli('plan-reopen','plan-reopen',w/'score.json','--out',w/'reopened.json')
assert json.loads((w/'plan.json').read_text())==json.loads((w/'reopened.json').read_text())
cli('compose-reopened','compose',w/'reopened.json','--out',w/'recompiled.json','--report',w/'recompiled-report.json')
assert (w/'score.json').read_bytes()==(w/'recompiled.json').read_bytes()
# A later external clip edit must not mutate the plan's embedded source.
plan_hash=digest(w/'plan.json');clip_data=json.loads((w/'wave-edit.json').read_text());clip_data['title']='external changed after embedding';dump(w/'wave-edit.json',clip_data)
assert digest(w/'plan.json')==plan_hash
cli('render-full','render',w/'score.json','--out',w/'full','--fps',24,'--formats','svg,sheet','--loose-svg')
cli('render-range','render',w/'score.json','--out',w/'range','--start',1.1,'--end',3.3,'--fps',24,'--formats','svg,sheet','--loose-svg')
cli('range-replay','replay',w/'range','--out',w/'replay')
cli('range-audit','audit',w/'range')
full=json.loads((w/'full/poses.json').read_text());part=json.loads((w/'range/poses.json').read_text());repeat=json.loads((w/'replay/poses.json').read_text())
expected=[p for p in full if 1.1<=p['time']<3.3];assert part==expected==repeat
for i,p in enumerate(part):
    assert (w/f'range/svg/frame-{i:06}.svg').read_bytes()==(w/f'full/svg/frame-{p["frame"]:06}.svg').read_bytes()==(w/f'replay/svg/frame-{i:06}.svg').read_bytes()
RESULT['saved_workflow']={'full_frames':len(full),'range_frames':len(part),'range_equals_full_prefix':True,'replay_pose_and_svg_equal':True,'plan_reopen_exact':True,'recompiled_recipe_byte_equal':True,'external_clip_changes_do_not_change_plan':True};checkpoint()

# Independent known-answer affine target transfer (no production interpolation/rotation
# in the oracle), with changed length/anchor, nonzero torso rotation, retiming, fade,
# replacement followed by additive, explicit renamed chain mapping, and hold.
from pinjoint.composition import resolve_tasks,validate_plan,contact_schedule
base=json.loads((w/'reopened.json').read_text())['base'];base['contacts']=[]
base['tracks']['root']=[{'time':0,'value':[2.,3.]},{'time':9,'value':[2.,3.]}]
base['tracks']['rotation']=[{'time':0,'value':30.},{'time':9,'value':30.}]
dst='right_arm';c=base['rig']['chains'][dst];c['anchor']=[.4,.8];c['lengths']=[.7,.6]
angle=math.pi/6
def rot(v):return [v[0]*math.cos(angle)-v[1]*math.sin(angle),v[0]*math.sin(angle)+v[1]*math.cos(angle)]
u0=[.1,-.2];a=rot([.4+1.3*u0[0],.8+1.3*u0[1]])
base['tracks']['targets'][dst]=[{'time':0,'value':[2+a[0],3+a[1]]},{'time':9,'value':[2+a[0],3+a[1]]}]
clip=json.loads((w/'wave.json').read_text());clip['duration']=2.;clip['contacts']=[];clip['channels']={'targets':{'left_arm':[{'time':0,'value':[.2,.1],'curve':'linear'},{'time':2,'value':[.6,.5],'curve':'linear'}]}}
layer={'name':'affine','clip':clip,'at':1.,'duration':4.,'weight':.6,'fade_in':1.,'fade_out':0.,'mode':'replace','contacts':'ignore','hold':True,'offset':[0.,0.],'mapping':{'left_arm':'right_arm'}}
add=copy.deepcopy(layer);add.update(name='additive',mode='additive',weight=.25,fade_in=0.)
plan={'schema':'pinjoint-composition/v1','base':base,'layers':[layer,add],'contact_policy':'reject'};validate_plan(plan)
records=[]
for t in [0.,1.,1.25,1.5,2.,3.,5.,8.5]:
    elapsed=max(0.,min(4.,t-1));q=elapsed/4.;v=[.2+.4*q,.1+.4*q]
    fade=max(0,min(1,t-1));fade=fade*fade*(3-2*fade);weight=.6*fade if t>=1 else 0
    u=[(1-weight)*u0[j]+weight*v[j]+(.25*(v[j]-[.2,.1][j]) if t>=1 else 0) for j in range(2)]
    d=rot([.4+1.3*u[0],.8+1.3*u[1]]);expect=[2+d[0],3+d[1]];got=resolve_tasks(plan,t)['targets'][dst]
    err=math.dist(got,expect);assert err<2e-14,(t,got,expect)
    records.append({'time':t,'expected':expect,'observed':got,'error':err})
dump(RUN/'affine-known-answer-input.json',plan);RESULT['affine_oracle']={'cases':records,'max_error':max(r['error'] for r in records),'independent_math':'hand-written linear time map, smoothstep fade, weighted normalized target and cos/sin rigid transform'}

# Ownership includes a deliberate release, and weight zero must disable ownership.
contacts_plan=json.loads((w/'reopened.json').read_text());contacts_plan['layers']=contacts_plan['layers'][:1]
contacts_plan['layers'][0]['clip']['contacts']=[]
schedule,_,_=contact_schedule(contacts_plan)
assert not any(c['chain'] in ('left_leg','right_leg') for c in schedule)
contacts_plan['layers'][0]['weight']=0
schedule,_,_=contact_schedule(contacts_plan)
assert any(c['chain']=='left_leg' for c in schedule)
RESULT['contact_ownership_release_and_zero_weight']=True

# Conflict and impossible targets remain visible diagnostics, never an implicit success.
protected=w/'conflict-output.json';protected.write_text('reviewer protected existing output\n');old=digest(protected)
cli('conflict-reject','compose','examples/v3/conflict.plan.json','--out',protected,'--report',w/'should-not-exist.json','--force',expected=2)
assert digest(protected)==old and not (w/'should-not-exist.json').exists()
cli('conflict-explicit-later','compose','examples/v3/conflict.plan.json','--contact-policy','later','--out',w/'conflict-later.json','--report',w/'conflict-later-report.json')
conf=json.loads((w/'conflict-later-report.json').read_text());assert conf['contact_conflicts'] and not conf['diagnostics_passed']
cli('overreach-compose','compose','examples/v3/overreach.plan.json','--out',w/'overreach.json','--report',w/'overreach-report.json')
over=json.loads((w/'overreach-report.json').read_text());assert not over['diagnostics_passed'] and over['max_endpoint_residual']>.5
cli('overreach-check','check',w/'overreach.json','--out',w/'overreach-audit.json',expected=1)
RESULT['negative_composition']={'conflict_reject_preserved_output':True,'explicit_later_conflicts':len(conf['contact_conflicts']),'explicit_later_diagnostics_passed':conf['diagnostics_passed'],'overreach_max_residual':over['max_endpoint_residual'],'overreach_diagnostics_passed':over['diagnostics_passed']};checkpoint()

# Fresh geometry oracle: derive lengths, measured angles and world-anchor coordinates
# from saved points, without calling the tool's audit implementation.
geometry={}
for name,directory in [('v3-performance',ROOT/'outputs/v3/performance'),('reviewer-workflow',w/'full')]:
    s=json.loads((directory/'recipe.json').read_text());frames=json.loads((directory/'poses.json').read_text())
    metrics={'frames':len(frames),'max_bone_error':0.,'max_anchor_error':0.,'max_pin_error':0.,'max_angle_limit_excess':0.,'max_reported_residual_error':0.}
    for f in frames:
        theta=math.radians(f['rotation']);co,si=math.cos(theta),math.sin(theta)
        for n,ch in s['rig']['chains'].items():
            rec=f['chains'][n];pts=rec['points'];anchor=[f['root'][0]+ch['anchor'][0]*co-ch['anchor'][1]*si,f['root'][1]+ch['anchor'][0]*si+ch['anchor'][1]*co]
            metrics['max_anchor_error']=max(metrics['max_anchor_error'],math.dist(anchor,pts[0]))
            prev_angle=f['rotation']
            for j,length in enumerate(ch['lengths']):
                delta=[pts[j+1][k]-pts[j][k] for k in range(2)];absolute=math.degrees(math.atan2(delta[1],delta[0]));relative=absolute-prev_angle
                lo,hi=ch['limits'][j];equiv=min((relative+360*k for k in range(-3,4)),key=lambda x:max(lo-x,0,x-hi))
                metrics['max_angle_limit_excess']=max(metrics['max_angle_limit_excess'],lo-equiv,0.,equiv-hi)
                metrics['max_bone_error']=max(metrics['max_bone_error'],abs(math.hypot(*delta)-length));prev_angle=absolute
            metrics['max_reported_residual_error']=max(metrics['max_reported_residual_error'],abs(math.dist(pts[-1],rec['target'])-rec['residual']))
            for c in s.get('contacts',[]):
                if c['chain']==n and c['start']<=f['time']<c['end']:
                    metrics['max_pin_error']=max(metrics['max_pin_error'],math.dist(pts[-1],c['point']))
    assert metrics['max_bone_error']<1e-10 and metrics['max_anchor_error']<1e-10 and metrics['max_pin_error']<1e-7 and metrics['max_angle_limit_excess']<1e-7 and metrics['max_reported_residual_error']<1e-10,metrics
    geometry[name]=metrics
RESULT['independent_geometry']=geometry;checkpoint()

run('owner-tests',[sys.executable,'-m','unittest','discover','-s','tests','-p','test_*.py','-v'])
# Full decoding, not just a contact sheet. The image extracted below is viewed separately.
movies={'wave':ROOT/'outputs/wave/animation.mp4','bow':ROOT/'outputs/bow/animation.mp4','step':ROOT/'outputs/step/animation.mp4','v3-performance':ROOT/'outputs/v3/performance/animation.mp4'}
media={}
for n,p in movies.items():
    probe=run(n+'-probe',['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=width,height,avg_frame_rate,nb_read_frames,duration','-of','json',p])
    run(n+'-full-decode',['ffmpeg','-v','error','-i',p,'-f','null','-'])
    media[n]={'sha256':digest(p),'bytes':p.stat().st_size,'probe':json.loads(probe.stdout),'full_decode_exit':0}
run('v3-decoded-moments',['ffmpeg','-v','error','-i',movies['v3-performance'],'-vf','select=eq(n\\,0)+eq(n\\,31)+eq(n\\,61)+eq(n\\,92)+eq(n\\,154)+eq(n\\,184)+eq(n\\,215),scale=500:-1,tile=4x2','-frames:v','1','-y',RUN/'v3-decoded-moments.png'])
RESULT['media']=media
RESULT['complete']=True;checkpoint()
print('P14 independent V3 probes complete',flush=True)
