from pathlib import Path
import os,sys,json,hashlib,time,datetime,subprocess,shutil
sys.dont_write_bytecode=True
P=Path(__file__).resolve().parents[3];E=P/'docs/reviews/creative-v3-evidence';O=E/'flows-01';O.mkdir(exist_ok=True);(O/'tmp').mkdir(exist_ok=True)
env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','TMPDIR':str(O/'tmp'),'XDG_DATA_HOME':str(O/'xdg')}
cmds=[];results={}
def dump(p,j):p.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(name,args,expected=0,module=True):
 command=([sys.executable,'-m','shutterwatch']+list(map(str,args))) if module else list(map(str,args))
 start=datetime.datetime.now(datetime.timezone.utc).isoformat();t=time.perf_counter();r=subprocess.run(command,cwd=P,env=env,text=True,capture_output=True)
 (O/(name+'.stdout.txt')).write_text(r.stdout);(O/(name+'.stderr.txt')).write_text(r.stderr)
 item={'name':name,'command':command,'cwd':str(P),'started_at_utc':start,'seconds':time.perf_counter()-t,'exit_code':r.returncode,'expected_exit_code':expected,'stdout':str((O/(name+'.stdout.txt')).relative_to(P)),'stderr':str((O/(name+'.stderr.txt')).relative_to(P))};cmds.append(item);dump(O/'commands.json',cmds)
 print(name,r.returncode,round(item['seconds'],3),flush=True);assert r.returncode==expected,(name,r.stderr[-1500:]);return r

def payload(p):return json.loads(p.read_text())['payload']
for name,expect in [('tutorial','won'),('capture','captured'),('retreat','retreated'),('campaign','campaign'),('cooperation-capture','captured'),('cooperation-escape','retreated'),('deadline','failed')]:
 extra=['--practice','4'] if name.startswith('cooperation-') else ['--practice','5'] if name=='deadline' else []
 replay=O/(name+'-replay.json')
 run(name,extra+['--new','--hub','--no-save','--plain','--quiet','--script',P/f'examples/{name}.commands','--expect',expect,'--export',replay])
 run(name+'-standalone-replay',['replay',replay])
 d=payload(replay);last=d['actions'][-1]['public'];results[name]={'actions':len(d['actions']),'final_digest':d['final_digest'],'status':last['status'],'mission':last['mission'],'tick':last['tick'],'inventory':last['inventory'],'support':last['support'],'completed':last['completed'],'replay_sha256':sha(replay),'route_scope':'Known map; author supplied route used as a regression path, not a blind play.'}
 dump(O/'result.partial.json',results)
full=payload(O/'campaign-replay.json');wins=[x['public'] for x in full['actions'] if x['command']=='extract' and x['public']['status']=='won']
assert len(wins)==8 and [x['mission'] for x in wins]==list(range(8)) and wins[-1]['completed']==list(range(8))
assert wins[-1]['inventory']=={'coin':6,'cloth':3,'smoke':2,'wedge':2}
results['campaign_chapters']=[{k:x[k] for k in ['mission','tick','carried','support','completed','inventory']} for x in wins]
commands=[x['command'] for x in full['actions']];split=len(commands)//2
for name,arr in [('campaign-prefix',commands[:split]),('campaign-suffix',commands[split:])]: (O/(name+'.commands')).write_text('\n'.join(arr)+'\n')
mid=O/'campaign-midpoint.json';run('campaign-prefix',['--new','--hub','--save',mid,'--plain','--quiet','--script',O/'campaign-prefix.commands'])
shutil.copy2(mid,O/'campaign-midpoint-frozen.json')
run('campaign-suffix-new-process',['--save',mid,'--plain','--quiet','--script',O/'campaign-suffix.commands','--expect','campaign','--export',O/'campaign-resumed-replay.json'])
r=payload(O/'campaign-resumed-replay.json');assert r['actions']==full['actions'] and r['final_digest']==full['final_digest'];results['campaign_new_process_resume']={'split_after_actions':split,'all_actions_and_final_digest_identical':True,'frozen_prefix_saved':True}
coop=payload(O/'cooperation-escape-replay.json');commands=[x['command'] for x in coop['actions']];results['cooperation_new_process_resume']=[]
for tick in [157,159]:
 split=next(i+1 for i,x in enumerate(coop['actions']) if x['public']['tick']==tick)
 prefix=O/f'coop-{tick}-prefix.commands';suffix=O/f'coop-{tick}-suffix.commands';prefix.write_text('\n'.join(commands[:split])+'\n');suffix.write_text('\n'.join(commands[split:])+'\n');save=O/f'coop-{tick}-save.json'
 run(f'coop-{tick}-prefix',['--practice','4','--new','--hub','--save',save,'--plain','--quiet','--script',prefix])
 frozen=O/f'coop-{tick}-frozen.json';shutil.copy2(save,frozen);state=payload(frozen)['state'];w=state['world']
 assert w['tick']==tick
 if tick==157:assert any(x['deliver']==159 and x['evidence_tick']==157 and 'B' in x['recipients'] for x in w['reports'])
 else:assert any(x['role']=='perimeter' and x['case']['evidence_tick']==157 for x in w['guards'])
 run(f'coop-{tick}-suffix-new-process',['--save',save,'--plain','--quiet','--script',suffix,'--expect','retreated','--export',O/f'coop-{tick}-resumed-replay.json'])
 restored=payload(O/f'coop-{tick}-resumed-replay.json');assert restored['actions']==coop['actions'] and restored['final_digest']==coop['final_digest']
 run(f'coop-{tick}-resumed-standalone-replay',['replay',O/f'coop-{tick}-resumed-replay.json'])
 results['cooperation_new_process_resume'].append({'tick':tick,'split_actions':split,'queued_reports_at_save':w['reports'],'guards_at_save':w['guards'],'history_and_final_digest_identical':True,'frozen_save_sha256':sha(frozen)})
old=P/'evidence/campaign-replay.json';oldpayload=payload(old);assert oldpayload['rules']==1
oldhash=sha(old);r=run('legacy-rules-1-auto-replay',['replay',old]);assert sha(old)==oldhash
results['legacy_auto_replay']={'path':str(old.relative_to(P)),'sha256':oldhash,'rules':1,'actions':len(oldpayload['actions']),'old_bytes_unchanged':True,'stdout':r.stdout.strip()}
# Genuine old save created with the preserved engine; current loader rejects without replacing its session.
sys.path.insert(0,str(P))
from shutterwatch.legacy_v1.engine import Session as Legacy
from shutterwatch.legacy_v1.storage import save as legacy_save
from shutterwatch.engine import Session
from shutterwatch.cli import App
from shutterwatch.storage import atomic_json,read_payload,save as current_save,load
import contextlib,io
legacy=Legacy();assert legacy.command('start 0').ok;assert legacy.command('creep e').ok;oldsave=O/'real-rule1-save.json';legacy_save(legacy,oldsave);oldsavehash=sha(oldsave)
current=Session();assert current.command('start 0').ok;assert current.command('creep n').ok;app=App(current,save_path=None,quiet=True);digest=current.digest();capture=io.StringIO()
with contextlib.redirect_stdout(capture),contextlib.redirect_stderr(capture):keep,accepted=app.execute('load '+str(oldsave))
assert keep and not accepted and app.session is current and current.digest()==digest and sha(oldsave)==oldsavehash
(O/'current-rejects-rule1-save.txt').write_text(capture.getvalue());results['current_rejects_rule1_save']={'accepted':accepted,'session_and_old_file_unchanged':True,'diagnostic':capture.getvalue()}
# A re-sealed public-state lie must fail actual replay, not merely checksum validation.
tamper=payload(O/'tutorial-replay.json');tamper['actions'][7]['public']['map'][2]='?'+tamper['actions'][7]['public']['map'][2][1:];fake=O/'resealed-public-map-tamper.json';atomic_json(fake,tamper)
run('resealed-public-map-replay-rejected',['replay',fake],2)
run('manual-pty-replay',['replay',E/'manual-pty/manual-replay.json'])
run('manual-pty-reopened-replay',['replay',E/'manual-pty/reopened-replay.json'])
run('all-owner-tests',[sys.executable,'-m','unittest','discover','-s','tests','-v'],module=False)
results['tamper_rejected']=True;results['complete']=True;dump(O/'result.json',results)
print('P13 full flows complete',flush=True)
