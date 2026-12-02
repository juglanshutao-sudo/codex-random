from pathlib import Path
import sys,json,hashlib,datetime,time,itertools,random,copy
sys.dont_write_bytecode=True
P=Path(__file__).resolve().parents[3];sys.path.insert(0,str(P));E=P/'docs/reviews/creative-v3-evidence';O=E/'oracles-01';O.mkdir(exist_ok=True)
from shutterwatch.engine import Session
from shutterwatch.ai import make_guard,Observation,decide
from shutterwatch.perception import sound_field
from shutterwatch import render
records=[];R={}
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def probe(name,f):
 t=time.perf_counter();start=datetime.datetime.now(datetime.timezone.utc).isoformat()
 try:r=f()
 except Exception as e:
  records.append({'name':name,'started_at_utc':start,'seconds':time.perf_counter()-t,'exit_code':1,'error':repr(e)});dump(O/'commands.json',records);raise
 records.append({'name':name,'command':[sys.executable,str(Path(__file__)),'probe:'+name],'started_at_utc':start,'seconds':time.perf_counter()-t,'exit_code':0,'kind':'in-process independent API probe'});dump(O/'commands.json',records);dump(O/(name+'.json'),r);R[name]=r;print(name,'passed',round(time.perf_counter()-t,3),flush=True)

def tutorial_lamps():
 out=[]
 for command in ['use lamp0','cover lamp0']:
  s=Session()
  for c in ['start 0']+['creep e']*4+['creep n']*2:assert s.command(c).ok
  before=s.state_dict();reply=s.command(command);assert reply.ok
  frame=render.frame(s,width=80,height=40,color=False);(O/(command.replace(' ','-')+'-screen.txt')).write_text(frame)
  assert '灯已熄灭' in frame and '门 (10,6)' in frame and 'peek e' in frame and 'use annex' in frame
  lamps=s.world['lights'];lamp=next(x for x in lamps if x['id']=='lamp0');other=next(x for x in lamps if x['id']!='lamp0')
  assert not other.get('covered') and s.world['circuits'][other['group']]
  if command.startswith('use'):assert s.world['inventory']['cloth']==3 and not s.world['circuits'][lamp['group']] and not lamp.get('covered')
  else:assert s.world['inventory']['cloth']==2 and lamp['covered'] and s.world['circuits'][lamp['group']]
  after=s.state_dict();history=copy.deepcopy(s.history)
  if command.startswith('cover'):
   bad=s.command('cover lamp0');assert not bad.ok and s.state_dict()==after and s.history==history
   neighbor={'duplicate_cover_rejected_without_time_or_inventory_change':True}
  else:
   good=s.command('use lamp0');assert good.ok and '灯已熄灭' not in render.frame(s,width=80,height=40,color=False)
   neighbor={'toggle_back_on_restores_appropriate_hint':True}
  out.append({'command':command,'before':before['world']['inventory'],'after':after['world']['inventory'],'player':after['world']['player'],'tick':after['world']['tick'],'lamp':lamp,'other_lamp':other,'correct_next_hint':True,'neighbor':neighbor})
 return {'finding':'P13-CR-OBS-001','status':'closed','cases':out}
probe('tutorial-switch-and-cover',tutorial_lamps)

def acoustic_oracle():
 rng=random.Random(93017);cases=[];loss={'.':2,',':4,'=':1,':':2,'v':4};ds=[(0,-1),(1,0),(0,1),(-1,0)]
 for n in range(96):
  width,height=10,9;grid=['#'*width]+['#'+''.join(rng.choice('...,,=::v#') for _ in range(width-2))+'#' for _ in range(height-2)]+['#'*width]
  floors=[(x,y) for y in range(height) for x in range(width) if grid[y][x]!='#'];origin=rng.choice(floors);loudness=rng.randint(0,44)
  doors={f'{x},{y}':{'open':rng.choice([True,False])} for x,y in floors if rng.random()<.13}
  # Independent Bellman-Ford relaxation over explicit directed entered-cell costs; no production Dijkstra or MATERIALS reference.
  dist={p:float('inf') for p in floors};dist[origin]=0
  for _ in range(len(floors)-1):
   changed=False
   for x,y in floors:
    for dx,dy in ds:
     q=(x+dx,y+dy)
     if q not in dist:continue
     cost=loss[grid[q[1]][q[0]]]+(7 if f'{q[0]},{q[1]}' in doors and not doors[f'{q[0]},{q[1]}']['open'] else 0)
     if dist[(x,y)]+cost<dist[q]:dist[q]=dist[(x,y)]+cost;changed=True
   if not changed:break
  expected={p:int(loudness-d) for p,d in dist.items() if d<loudness};got=sound_field(grid,doors,origin,loudness)
  assert got==expected,(n,origin,loudness,got,expected)
  cases.append({'case':n,'grid':grid,'doors':doors,'origin':origin,'loudness':loudness,'expected_positive_energy':{f'{x},{y}':v for (x,y),v in sorted(expected.items())},'equal':True})
 return {'seed':93017,'cases':cases,'oracle':'independent explicit graph Bellman-Ford; entered material losses and +7 closed door from public rules','passed':len(cases)}
probe('independent-sound-graph',acoustic_oracle)

def evidence_clock():
 terrain=('#'*17,'#'+'.'*15+'#','#'*17)
 def msg(source='A',tick=10,kind='sound',expiry=28):return {'from':source,'origin':[3,1],'target':[7,1],'evidence_tick':tick,'kind':kind,'strength':12,'expires':expiry,'deliver':tick+2,'recipients':['B'],'formation':['B']}
 g=make_guard('B',(14,1),'w',[(14,1)],team=['A','B']);g['next_move']=999;trace=[]
 for tick in range(12,31):
  messages=[msg(expiry=999)] if tick in [12,13,18,22,23,28,29] else []
  _,report=decide(g,Observation(reports=messages,terrain=terrain),lambda a,b:None,tick)
  assert report is None
  if tick<28:
   assert g['case']['evidence_tick']==10 and g['case']['expires']==28
   assert g['post']==([10,1] if tick<18 else [12,1])
   assert g['phase']==('fresh' if tick<18 else 'aged')
  else:assert g['case'] is None and g['role']=='patrol'
  trace.append({'tick':tick,'guard':copy.deepcopy(g),'outgoing_report':report})
 limits=[]
 for now,valid in [(9,False),(22,True),(23,False)]:
  b=make_guard('B',(14,1),'w',[(14,1)],team=['A','B']);decide(b,Observation(reports=[msg()],terrain=terrain),lambda a,b:None,now);assert (b['case'] is not None)==valid;limits.append({'tick':now,'accepted':valid})
 ties=[]
 for order in [('A','Z'),('Z','A')]:
  b=make_guard('B',(14,1),'w',[(14,1)],team=['A','B','Z']);decide(b,Observation(reports=[msg(x) for x in order],terrain=terrain),lambda a,b:None,12);assert b['case']['source']=='A';ties.append({'input_order':order,'guard':b})
 assert ties[0]['guard']==ties[1]['guard']
 # Direct current sight is newer legal evidence and supersedes the older assigned post.
 b=make_guard('B',(14,1),'w',[(14,1)],team=['A','B']);decide(b,Observation(reports=[msg()],terrain=terrain),lambda a,b:None,12)
 decide(b,Observation(seen=(13,1),visibility=22,reports=[msg()],terrain=terrain),lambda a,b:None,15)
 assert b['role']=='investigator' and b['case']['source']=='B' and b['case']['evidence_tick']==15 and b['case']['expires']==39 and b['post'] is None
 return {'trace':trace,'age_boundaries':limits,'tie_permutations':ties,'new_direct_sight':b,'expected_posts_from_hand_solved_single_corridor':{'fresh':[10,1],'aged':[12,1]},'no_relay_or_expiry_extension':True}
probe('independent-evidence-age-and-post',evidence_clock)

def synthetic(grid,player,guards,doors=None,lights=None):
 s=Session();assert s.command('start 0').ok;m=copy.deepcopy(s.definition());m['grid']=list(grid);m['deadline']=None;s.definition=lambda:m
 s.world.update(player=list(player),guards=copy.deepcopy(guards),doors=copy.deepcopy(doors or {}),lights=copy.deepcopy(lights or []),circuits={'lit':True},objects=[],flags=[],smoke=[],reports=[],log=[],sounds=[],heard_reports=[],memory={},visible=[],known_doors={},deadline=None,tick=0,status='active',last_exposure='尚无目击证据。')
 s._visibility();return s

def legal_reports():
 grid=('#'*15,'#'+'.'*13+'#','#'*15,'#'+'.'*13+'#','#'*15);out=[]
 for opened in [False,True]:
  guards=[make_guard('A',(1,1),'w',[(1,1)],team=['A','B']),make_guard('B',(11,1),'e',[(11,1)],team=['A','B'])]
  door={'6,1':{'id':'voice-gate','pos':[6,1],'open':opened,'locked':True,'jam':0}}
  s=synthetic(grid,(3,3),guards,door)
  assert not any(s.guard_sees(g) for g in s.world['guards'])
  s._advance(1,[{'pos':[1,1],'loudness':12,'kind':'sound'}]);w=s.world
  assert bool(w['reports'])==opened
  queued=copy.deepcopy(w['reports']);assert not w['heard_reports']
  if opened:assert queued[0]['recipients']==['B'] and queued[0]['deliver']==3 and queued[0]['evidence_tick']==1 and queued[0]['expires']==19
  s._advance(1);b=next(g for g in w['guards'] if g['id']=='B');assert b['role']=='patrol'
  s._advance(1);assert b['role']==('perimeter' if opened else 'patrol')
  assert b['report_count']==0
  out.append({'door_open':opened,'source_voice':24,'hand_computed_B_energy':4 if opened else 0,'queued_at_tick1':queued,'at_tick3_guard_B':copy.deepcopy(b),'player_heard_reports':w['heard_reports']})
 return {'two_tick_transport_and_real_acoustic_recipient_filter':out,'scope':'Synthetic fixture exercises real Session._advance, actual line-of-sight and actual sound; no observation monkeypatch.'}
probe('actual-local-report-propagation',legal_reports)

def hidden_invariance():
 grid=('#'*17,'#'+'.'*15+'#','#'*17,'#'+'.'*15+'#','#'*17)
 guards=[make_guard(ident,(x,1),'e',[(x,1)],team=['A','B','C']) for ident,x in [('A',2),('B',8),('C',14)]]
 baseline=None;cases=[]
 for px in [2,3,4,6,8,10,12,14]:
  for order in itertools.permutations(range(3)):
   s=synthetic(grid,(px,3),[guards[i] for i in order]);trace=[]
   for tick in range(1,31):
    assert not any(s.guard_sees(g) for g in s.world['guards'])
    s._advance(1,[{'pos':[4,1],'loudness':12,'kind':'sound'}] if tick==1 else [])
    assert s.active and not any(s.guard_sees(g) for g in s.world['guards']) and not s.world['heard_reports']
    trace.append({'tick':tick,'guards':sorted(copy.deepcopy(s.world['guards']),key=lambda x:x['id']),'reports':copy.deepcopy(s.world['reports'])})
   if baseline is None:baseline=trace
   assert trace==baseline,(px,order)
   cases.append({'hidden_player':[px,3],'input_guard_order':[guards[i]['id'] for i in order],'ticks':30,'trace_sha256':digest(trace),'same_guard_and_report_trajectory':True})
 assert any(g['role']=='perimeter' for step in baseline for g in step['guards'])
 # Intel is an audible historical record. Changes to unobserved live guard assignments cannot update it.
 s=synthetic(grid,(2,3),guards);s.world['heard_reports']=[{'tick':2,'speaker':'A','role':'investigator','anchor':[4,1],'evidence_tick':1,'expires':19,'post':None,'kind':'sound'}];s.world['tick']=10
 before=render.intel(s);s.world['guards'][1].update(role='perimeter',post=[13,1],target=[12,1],mode='watch');assert render.intel(s)==before
 s.world['tick']=19;expired=render.intel(s);assert '已于 t19 过期' in expired and '(13,1)' not in expired
 return {'cases':cases,'baseline_full_trace':baseline,'sealed_geometry':grid,'total_counterfactual_ticks':len(cases)*30,'historical_intel_before':before,'historical_intel_at_expiry':expired,'no_guard_sees_any_hidden_player':True}
probe('hidden-player-and-array-order-counterfactual',hidden_invariance)

def synchronous_door():
 grid=('#'*11,'#'*11,'#'*11,'#'+'.'*9+'#','#'*11);traces=[]
 a=make_guard('A',(4,3),'e',[(6,3)],team=['A','B']);a['next_move']=1
 b=make_guard('B',(7,3),'w',[(7,3)],team=['A','B']);b['next_move']=999
 door={'5,3':{'id':'sampling-gate','pos':[5,3],'open':False,'locked':False,'jam':0}}
 lights=[{'id':'test-light','pos':[3,3],'radius':10,'group':'lit','covered':False}]
 for order in [[a,b],[b,a]]:
  s=synthetic(grid,(3,3),order,door,lights);assert not s.guard_sees(next(g for g in s.world['guards'] if g['id']=='B'))
  trace=[]
  for tick in [1,2]:
   s._advance(1);by={g['id']:g for g in s.world['guards']}
   assert s.world['doors']['5,3']['open']
   if tick==1:assert by['B']['case'] is None and by['B']['seen_ticks']==0
   else:assert by['B']['case']['kind']=='sight' and by['B']['evidence_tick']==2 and by['B']['seen_ticks']==1
   trace.append({'tick':tick,'doors':copy.deepcopy(s.world['doors']),'guards':sorted(copy.deepcopy(s.world['guards']),key=lambda x:x['id'])})
  traces.append(trace)
 assert traces[0]==traces[1]
 return {'input_orders':['AB','BA'],'identical_trajectories':True,'trace':traces[0],'manual_expected_behavior':'A opens the intervening door during tick 1; B still uses the pre-opening observation that tick and first sees the player at tick 2.'}
probe('simultaneous-perception-door-opening',synchronous_door)

def invalid_atomicity():
 s=Session();assert s.command('start 0').ok;before=s.state_dict();history=copy.deepcopy(s.history);cases=[]
 for command in ['wait 0','wait 31','wait NaN','creep q','throw 100 100','cover unknown','start 9','take missing','unknown-action','stance fly','"unterminated']:
  reply=s.command(command);assert not reply.ok and reply.elapsed==0 and s.state_dict()==before and s.history==history,command
  cases.append({'command':command,'reply':reply.text,'no_state_time_history_change':True})
 return cases
probe('invalid-input-atomicity',invalid_atomicity)
R['complete']=True;dump(O/'result.json',R);print('P13 independent oracles complete',flush=True)
