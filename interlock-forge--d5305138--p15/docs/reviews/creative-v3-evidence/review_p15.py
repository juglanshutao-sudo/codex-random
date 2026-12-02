"""Independent final P15 review; production and original evidence stay read-only."""
from pathlib import Path
import copy,datetime,gzip,hashlib,json,os,platform,shutil,signal,subprocess,sys,time
E=Path(__file__).resolve().parent;ROOT=E.parents[2];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(E))
from independent_oracles import graph,sweep_trace,stl_read,erosion_volume,overlap_during
from interlock_forge.model import load_recipe,make_recipe,revised
from interlock_forge.search import SearchSession
RUN=E/'run-01';RUN.mkdir(exist_ok=False);(RUN/'tmp').mkdir()
ENV={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(ROOT),'TMPDIR':str(RUN/'tmp')}
COMMANDS=[];R={}
def dump(p,x):p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stable(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def save():dump(RUN/'result.json',R)
def run(name,args,expected=0):
    argv=list(map(str,args));started=datetime.datetime.now(datetime.timezone.utc).isoformat();t=time.monotonic();p=subprocess.run(argv,cwd=ROOT,env=ENV,capture_output=True,text=True)
    (RUN/(name+'.stdout.txt')).write_text(p.stdout);(RUN/(name+'.stderr.txt')).write_text(p.stderr)
    row={'name':name,'argv':argv,'cwd':str(ROOT),'started_at_utc':started,'seconds':time.monotonic()-t,'exit_code':p.returncode};COMMANDS.append(row);dump(RUN/'commands.json',COMMANDS);print(name,p.returncode,round(row['seconds'],3),flush=True)
    assert p.returncode==expected,(name,p.stdout[-800:],p.stderr[-2000:]);return p
def cli(name,*args,expected=0):return run(name,[sys.executable,'-m','interlock_forge',*args],expected)
def api(name,func):
    t=time.monotonic();started=datetime.datetime.now(datetime.timezone.utc).isoformat();value=func();dump(RUN/(name+'.json'),value)
    COMMANDS.append({'name':name,'operation':'reviewer Python probe in review_p15.py','started_at_utc':started,'seconds':time.monotonic()-t,'exit_code':0});dump(RUN/'commands.json',COMMANDS);print(name,'passed',round(time.monotonic()-t,3),flush=True);return value
dump(RUN/'environment.json',{'reviewer':'/root/review_creative','implementation_participation':False,'python':sys.version,'platform':platform.platform()})

def matrix():
    results={}
    for slug in ['apprentice','paired-slide','changed-key']:
        recipe=load_recipe(ROOT/'examples'/f'{slug}.json');mono=SearchSession(recipe,max_seconds=120);mr=mono.run();assert mr['status']=='solved' and mr['finished']
        split=SearchSession(recipe,max_seconds=120);cuts=[];checkpoint=RUN/(slug+'-split.gz')
        for amount in [0,1,7,59,131,1301,5003,1000000]:
            result=split.run(pause_after=amount);before=split.logical_state();split.save(checkpoint);split=SearchSession.load(checkpoint,recipe)
            assert split.logical_state()==before
            cuts.append({'requested_additional_work':amount,'work_units':split.work_units,'phase':split.phase,'current':[t.current['cursor'] if t.current else None for t in split.tasks],'pending':[t.pending is not None for t in split.tasks],'checkpoint_sha256':sha(checkpoint),'logical_sha256':stable(before)})
            if result['finished']:break
        assert result['finished'] and split.logical_state()==mono.logical_state()
        for t in split.tasks:
            assert len(t.visited)==len(t.nodes);assert t.work['units']==t.work['expanded']+t.work['candidate_queries']+t.work['admissions']
        dump(RUN/(slug+'-monolithic-result.json'),mr)
        results[slug]={'split_equals_all_logical_fields':True,'logical_sha256':stable(mono.logical_state()),'cuts':cuts,'session_work_units':mono.work_units,'first_level':mr['first_release']['minimum_level'],'recursive_prefix_depth':mr['metrics']['recursive_prefix_depth'],'independent_whole_segment_sweep':sweep_trace(recipe,mr)}
        # Old shipped solution remains a legal certificate; its old explored counts
        # are historical, not silently substituted for the full V3 graph.
        old=json.loads((ROOT/'examples'/f'{slug}.solution.json').read_text());results[slug]['legacy_certificate_sweep']=sweep_trace(recipe,old)
        first=SearchSession(recipe,mode='first',max_seconds=120);first.run();oracle=graph(recipe,first=True)
        assert first.tasks[0].nodes==oracle['nodes'] and list(first.tasks[0].queue)==oracle['queue'] and first.tasks[0].expanded_ids==oracle['expanded_ids']
        assert first.tasks[0].work['units']==oracle['units'] and first.tasks[0].work['candidate_queries']==oracle['candidate_queries']
        results[slug]['independent_first_graph']={'nodes':len(oracle['nodes']),'expanded':len(oracle['expanded_ids']),'units':oracle['units'],'level':oracle['level'],'full_discovery_parent_action_queue_equality':True}
        if slug!='changed-key':
            full=SearchSession(recipe,mode='full',max_seconds=120);full.run();oracle=graph(recipe)
            assert full.tasks[0].nodes==oracle['nodes'] and list(full.tasks[0].queue)==oracle['queue'] and full.tasks[0].expanded_ids==oracle['expanded_ids'] and full.tasks[0].work['units']==oracle['units']
            results[slug]['independent_full_graph']={'nodes':len(oracle['nodes']),'expanded':len(oracle['expanded_ids']),'units':oracle['units'],'full_discovery_parent_action_queue_equality':True}
    # A fresh asymmetric small fixture, not one of the author's known-answer graphs.
    small=make_recipe({'A':[(0,0,0),(0,1,0),(0,2,0)],'B':[(1,0,0),(1,1,0)],'C':[(1,2,0)]},goals={'first_key':'C'})
    s=SearchSession(small,mode='full',radius=2,max_depth=6);s.run();oracle=graph(small,radius=2,depth_limit=6)
    assert s.tasks[0].nodes==oracle['nodes'] and s.tasks[0].work['units']==oracle['units'];dump(RUN/'independent-small-recipe.json',small)
    results['asymmetric_small']={'nodes':len(oracle['nodes']),'units':oracle['units'],'full_discovery_and_parent_equality':True}
    return results
R['search_matrix']=api('search-matrix',matrix);save()

def budgets():
    recipe=load_recipe(ROOT/'examples/paired-slide.json');s=SearchSession(recipe,max_states=1,max_seconds=120);first=s.run();assert first['reason']=='state_budget' and s.tasks[0].pending
    before=s.tasks[0].payload();units=s.work_units;s.save(RUN/'pending.gz');s=SearchSession.load(RUN/'pending.gz',recipe);s.extend(add_states=99999);s.run(pause_after=1)
    after=s.tasks[0].payload();assert s.work_units==units+1 and after['work']['candidate_queries']==before['work']['candidate_queries'] and after['nodes'][1]==before['pending'] and after['current']==before['current']
    out={'pending_admission':{'before_work':units,'after_work':s.work_units,'candidate_not_repeated':True,'saved_pending_became_exact_node':True,'cursor_unchanged':True}}
    n=SearchSession(recipe,max_nodes=1,max_work=1,max_seconds=120);assert n.run()['reason']=='work_budget';n.extend(add_work=1000000);assert n.run()['reason']=='node_budget';used=n.work_units;n.extend(add_nodes=49999);assert n.run()['status']=='solved'
    out['node_work']={'intermediate_work':used,'final_work':n.work_units,'counts_not_reset':True}
    timed=SearchSession(recipe,max_seconds=1e-12);tr=timed.run();assert tr['reason']=='time_budget' and timed.work_units==0;t0=timed.elapsed_search_seconds;timed.extend(add_seconds=120);assert timed.run()['status']=='solved' and timed.elapsed_search_seconds>=t0
    out['time_budget']={'initial_units':0,'final_units':timed.work_units,'elapsed_cumulative':True}
    for label,limits in [('single_only',{'max_group':1}),('depth_one',{'max_depth':1}),('radius_zero',{'radius':0})]:
        ss=SearchSession(recipe,**limits);rr=ss.run();assert rr['finished'] and not rr['resumable'] and rr['status']=='unknown';logical=ss.logical_state();ss.extend(add_work=10000,add_nodes=1000);ss.run();assert ss.logical_state()==logical
        out[label]={'status':rr['status'],'finished':rr['finished'],'reason':rr['reason'],'minimum_proven':rr['first_release']['minimum_proven']}
    a=load_recipe(ROOT/'examples/apprentice.json');m=SearchSession(a);m.run();cut=m.tasks[0].work['units'];s=SearchSession(a);rr=s.run(pause_after=cut);assert rr['status']=='unknown' and rr['moves']==[] and rr['search_tasks'][0]['status']=='solved' and rr['active_phase']=='first_release';out['full_done_first_pending']={'units':cut,'status':rr['status'],'finished':rr['finished'],'active_phase':rr['active_phase']}
    mid=SearchSession(recipe);mid.run(pause_after=211);mid.save(RUN/'mid.gz');original=(RUN/'mid.gz').read_bytes();a=SearchSession.load(RUN/'mid.gz');b=SearchSession.load(RUN/'mid.gz');a.run(pause_after=17);a.save(RUN/'mid.gz');advanced=(RUN/'mid.gz').read_bytes();b.run(pause_after=19)
    try:b.save(RUN/'mid.gz');raise AssertionError('stale writer accepted')
    except ValueError as err:out['stale_writer']=str(err)
    assert (RUN/'mid.gz').read_bytes()==advanced;b.save(RUN/'stale-branch.gz')
    body=mid.payload();mutations={
      'queue-missing':lambda x:x['tasks'][0]['queue'].clear(),
      'cursor-outside':lambda x:x['tasks'][0]['current'].__setitem__('cursor',999999),
      'parent-self':lambda x:x['tasks'][0]['nodes'][1].__setitem__(2,1),
      'work-reset':lambda x:x['tasks'][0]['work'].__setitem__('units',0),
      'version':lambda x:x.__setitem__('engine_version','different-order'),
    };negative={}
    for name,change in mutations.items():
        x=copy.deepcopy(body);change(x);raw=json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode();envelope={'format':'interlock-forge/checkpoint','format_version':1,'body_sha256':hashlib.sha256(raw).hexdigest(),'body':x};path=RUN/(name+'.gz');path.write_bytes(gzip.compress(json.dumps(envelope,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode(),mtime=0));old=sha(path)
        try:SearchSession.load(path,recipe);raise AssertionError(name+' accepted')
        except ValueError as err:negative[name]=str(err)
        assert sha(path)==old
    out['resealed_structural_damage']=negative;out['integrity_boundary']='checksum and structural invariants are not authentication or a proof against deliberately resealed omitted history'
    return out
R['budgets_and_checkpoint_negatives']=api('budgets-and-checkpoints',budgets);save()

w=RUN/'workflow';w.mkdir();recipe=w/'new.json';checkpoint=w/'search.gz';solution=w/'result.json'
cli('init','init',w/'source.json','--preset','paired-slide')
cli('revise','revise',w/'source.json',recipe,'--first-key','B','--min-level',3,'--title','Reviewer interlock: 45.6 mm')
cli('edit','edit',recipe,'--transfer','0,0,0','D','C','--pitch',11.4,'--inset',.17)
before=sha(recipe);cli('invalid-edit','edit',recipe,'--add','A','63,63,63',expected=2);assert sha(recipe)==before
cli('inspect','inspect',recipe,'--slices')
cli('solve-state-budget','solve',recipe,'-o',solution,'--states',1,'--checkpoint',checkpoint,'--seconds',120)
rr=json.loads(solution.read_text());assert rr['reason']=='state_budget';work0=rr['session_work_units'];checkpoint0=checkpoint.read_bytes()
cli('resume-one-admission','resume',recipe,checkpoint,'-o',solution,'--checkpoint-out',w/'branch.gz','--add-states',99999,'--pause-after',1)
rr=json.loads(solution.read_text());assert rr['session_work_units']==work0+1 and checkpoint.read_bytes()==checkpoint0
cli('resume-cursor','resume',recipe,w/'branch.gz','-o',solution,'--pause-after',73)
rr=json.loads(solution.read_text());assert rr['session_work_units']==work0+74
cli('wrong-config','resume',recipe,w/'branch.gz','-o',solution,'--radius',7,expected=2)
cli('solve-complete','resume',recipe,w/'branch.gz','-o',solution,'--add-seconds',120)
rr=json.loads(solution.read_text());assert rr['status']=='solved' and rr['targets_met'];cli('trace-validate','validate',recipe,solution)
cli('checkpoint-info','checkpoint-info',w/'branch.gz')
cli('independent-continuous-run','solve',recipe,'-o',w/'continuous.json','--seconds',120)
continuous=json.loads((w/'continuous.json').read_text());assert continuous['moves']==rr['moves'] and continuous['search_tasks']==rr['search_tasks'] and continuous['session_work_units']==rr['session_work_units']
cli('export','export',recipe,'--solution',solution,'--out-dir',w/'parts')
cli('openscad-roundtrip','mesh-check',w/'parts/A.stl')
run('openscad-actual',['openscad','--export-format','binstl','-o',w/'openscad-A.stl',w/'parts/A.scad'])
cli('changed-recipe','edit',recipe,'--title','Changed identity must not resume','-o',w/'changed.json')
old=sha(w/'branch.gz');cli('wrong-recipe','resume',w/'changed.json',w/'branch.gz','-o',w/'wrong.json',expected=2);assert sha(w/'branch.gz')==old and not (w/'wrong.json').exists()
R['new_process_workflow']={'initial_work':work0,'after_admission':work0+1,'after_cursor':work0+74,'final_work':rr['session_work_units'],'all_search_tasks_equal_continuous':True,'first_level':rr['first_release']['minimum_level'],'independent_whole_segment_sweep':sweep_trace(load_recipe(recipe),rr),'invalid_edit_unchanged':True,'wrong_config_and_identity_rejected':True};save()

# Actual POSIX signals after the public ready barrier, then a new-process recovery.
signals={}
for sig in (signal.SIGINT,signal.SIGTERM):
    cp=w/(sig.name+'.gz');out=w/(sig.name+'.json');argv=[sys.executable,'-m','interlock_forge','solve',str(recipe),'-o',str(out),'--checkpoint',str(cp),'--seconds','120'];start=time.monotonic();stamp=datetime.datetime.now(datetime.timezone.utc).isoformat()
    p=subprocess.Popen(argv,cwd=ROOT,env=ENV,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    ready=p.stdout.readline();assert 'Search ready' in ready;time.sleep(.017);p.send_signal(sig);stdout,stderr=p.communicate(timeout=30)
    (RUN/(sig.name+'.stdout.txt')).write_text(ready+stdout);(RUN/(sig.name+'.stderr.txt')).write_text(stderr);assert p.returncode==0
    stopped=json.loads(out.read_text());assert stopped['reason']=='interrupt_pause' and stopped['session_work_units']>0
    COMMANDS.append({'name':sig.name,'argv':argv,'cwd':str(ROOT),'started_at_utc':stamp,'seconds':time.monotonic()-start,'exit_code':p.returncode,'signal':sig.name,'barrier':ready.strip()});dump(RUN/'commands.json',COMMANDS)
    cli(sig.name+'-resume','resume',recipe,cp,'-o',out);done=json.loads(out.read_text());assert done['search_tasks']==continuous['search_tasks'] and done['moves']==continuous['moves']
    signals[sig.name]={'paused_work':stopped['session_work_units'],'final_work':done['session_work_units'],'same_full_result':True}
R['actual_signals']=signals;save()

def meshes():
    sets=[(slug,ROOT/'examples'/f'{slug}.json',ROOT/'examples/exports'/slug) for slug in ('apprentice','paired-slide','changed-key')]
    sets += [('author-v3',ROOT/'evidence/v3/run/custom/recipe.json',ROOT/'evidence/v3/run/custom/parts'),('reviewer-new',recipe,w/'parts')]
    rows=[]
    for label,rp,parts in sets:
        r=json.loads(rp.read_text());pitch=r['manufacturing']['pitch_mm'];inset=r['manufacturing']['inset_mm']
        for piece in r['pieces']:
            path=parts/(piece['id']+'.stl');m=stl_read(path);expected=erosion_volume(piece['cells'],pitch,inset)
            bound=[[min(c[k] for c in piece['cells'])*pitch+inset for k in range(3)],[(max(c[k] for c in piece['cells'])+1)*pitch-inset for k in range(3)]]
            err=max(abs(m['bounds_mm'][side][k]-bound[side][k]) for side in range(2) for k in range(3));verr=abs(m['volume_mm3']-expected)
            assert err<1e-5 and verr<.04,(label,piece['id'],m['volume_mm3'],expected)
            rows.append({'design':label,'piece':piece['id'],'path':str(path.relative_to(ROOT)),'sha256':sha(path),'pitch_mm':pitch,'inset_mm':inset,**m,'independent_erosion_volume_mm3':expected,'max_bound_error_mm':err,'volume_error_mm3':verr})
    roundtrip=stl_read(w/'openscad-A.stl');direct=next(x for x in rows if x['design']=='reviewer-new' and x['piece']=='A');assert abs(roundtrip['volume_mm3']-direct['volume_mm3'])<.04
    return {'count':len(rows),'meshes':rows,'openscad_actual_readback':roundtrip,'method':'reviewer binary STL unpack, exact float vertex welding, opposite oriented edge incidence, connected face graph, every vertex link a single cycle, signed volume, independent orthogonal erosion arrangement integration'}
R['manufacturing']=api('independent-manufacturing',meshes);save()

# Known endpoint-safe but intervening blocked motion must fail both independent and
# production validators; the positive fixture is deliberately different from examples.
bad_recipe=make_recipe({'A':[(0,0,0)],'B':[(2,0,0)]});bad_trace={'recipe_hash':bad_recipe['fingerprint'],'moves':[{'kind':'remove','pieces':['A'],'axis':'x','distance':4},{'kind':'remove','pieces':['B'],'axis':'y','distance':2}]};dump(w/'sweep-negative.json',bad_recipe);dump(w/'sweep-negative.solution.json',bad_trace)
assert overlap_during((0,0,0),(2,0,0),(4,0,0))
try:sweep_trace(bad_recipe,bad_trace);raise AssertionError('oracle accepted crossing')
except AssertionError as err:assert 'continuous collision' in str(err)
cli('crossing-rejected','validate',w/'sweep-negative.json',w/'sweep-negative.solution.json',expected=1)
R['endpoint_safe_crossing_rejected']=True;save()

# Run unchanged owner tests, relocating ONLY temporary-directory allocation to the
# review-owned directory because their default explicitly writes ROOT/evidence.
wrapper="import os,tempfile,unittest,sys; original=tempfile.TemporaryDirectory; review_tmp=os.environ['TMPDIR']; tempfile.TemporaryDirectory=lambda *a,**k: original(*a,**dict(k,dir=review_tmp)); result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.discover('tests')); sys.exit(not result.wasSuccessful())"
run('owner-tests-private-temp',[sys.executable,'-c',wrapper])
cli('new-render-video','render',recipe,'--solution',solution,'--out-dir',w/'media','--video')
movies={'paired-slide':ROOT/'media/paired-slide/assembly.mp4','changed-key':ROOT/'media/changed-key/assembly.mp4','author-v3':ROOT/'evidence/v3/run/custom/media/assembly.mp4','reviewer-new':w/'media/assembly.mp4'};media={}
for name,path in movies.items():
    p=run(name+'-probe',['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=width,height,avg_frame_rate,nb_read_frames,duration','-of','json',path]);run(name+'-decode',['ffmpeg','-v','error','-i',path,'-f','null','-'])
    media[name]={'sha256':sha(path),'bytes':path.stat().st_size,'probe':json.loads(p.stdout),'full_decode_exit':0}
run('decoded-v3-frames',['ffmpeg','-v','error','-i',movies['author-v3'],'-vf','select=eq(n\\,0)+eq(n\\,43)+eq(n\\,61)+eq(n\\,97)+eq(n\\,162)+eq(n\\,231),scale=550:-1,tile=3x2','-frames:v','1','-y',RUN/'decoded-v3-frames.png'])
run('decoded-new-frames',['ffmpeg','-v','error','-i',movies['reviewer-new'],'-vf','select=eq(n\\,0)+eq(n\\,43)+eq(n\\,61)+eq(n\\,97)+eq(n\\,162)+eq(n\\,231),scale=550:-1,tile=3x2','-frames:v','1','-y',RUN/'decoded-new-frames.png'])
R['media']=media;R['complete']=True;save();print('P15 independent review probes complete',flush=True)
