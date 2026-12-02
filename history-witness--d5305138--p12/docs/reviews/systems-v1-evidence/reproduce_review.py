"""Reviewer-written CLI cases and exhaustive register oracle, no source edits."""
import copy
import itertools
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
WORK=HERE/'run'
WORK.mkdir(exist_ok=True)
ENV=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(HERE/'tmp'))
commands=[]
sys.path.insert(0,str(ROOT))
from history_witness.history import parse_records,read_history
from history_witness.search import check,Limits
from history_witness.replay import replay

def run(name,args,code=0,*,cwd=ROOT,env=ENV):
    p=subprocess.run(list(map(str,args)),cwd=cwd,env=env,capture_output=True,text=True,timeout=120)
    (HERE/(name+'.stdout.txt')).write_text(p.stdout)
    (HERE/(name+'.stderr.txt')).write_text(p.stderr)
    commands.append({'name':name,'argv':list(map(str,args)),'cwd':str(cwd),
        'exit_code':p.returncode,'expected_exit_code':code,
        'stdout':name+'.stdout.txt','stderr':name+'.stderr.txt',
        'review_environment':{k:env[k] for k in ('PYTHONPATH','REVIEW_PLUGIN_MARKER') if k in env}})
    (HERE/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    assert p.returncode==code,(name,p.returncode,p.stdout[-2000:],p.stderr[-2000:])
    return p.stdout or p.stderr

def cli(name,args,code=0,env=ENV):
    return json.loads(run(name,[sys.executable,'-B','-m','history_witness',*args],code,env=env))

def meta(model='cas-register',initial=0):
    return {'type':'meta','format':'history-witness/v1','model':model,'initial':initial,'clock':'logical'}
def invoke(oid,op,args):
    return {'type':'invoke','id':oid,'client':oid,'op':op,'args':args}
def end(oid,kind='ok',result=None):
    row={'type':kind,'id':oid,'client':oid}
    if kind=='ok':row['result']=result
    return row
def save(name,events,model='cas-register',initial=0,equal=False):
    records=[meta(model,initial)]+[{**event,'time':17 if equal else i} for i,event in enumerate(events)]
    p=WORK/(name+'.jsonl')
    p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in records))
    return p

run('help',[sys.executable,'-B','-m','history_witness','--help'])
events=[invoke('uncertain','write',{'value':1}),end('uncertain','info'),
        invoke('completed','write',{'value':2}),end('completed'),
        invoke('observed','read',{}),end('observed',result=1),
        invoke('irrelevant','write',{'value':9})]
info=save('late-info-effect',events)
cert=WORK/'info-witness.json';analysis=WORK/'info-analysis.json';svg=WORK/'info.svg'
accepted=cli('info-effect',['check',info,'--output',analysis,'--witness',cert,'--svg',svg])
assert accepted['status']=='linearizable'
assert [s['id'] for s in accepted['witness']['order']]==['completed','uncertain','observed']
assert accepted['witness']['dropped']==['irrelevant']
verified=cli('reopen-replay',['replay',cert,'--output',WORK/'replay.json'])
assert verified['valid'] and verified['independent_builtin_evaluator']
cli('reopen-render',['render',info,'--analysis',analysis,'--output',WORK/'reopened.svg'])
ET.parse(svg);ET.parse(WORK/'reopened.svg')
bad=copy.deepcopy(events);bad[1]['type']='fail'
fail=save('guaranteed-no-effect',bad)
assert cli('fail-is-no-effect',['check',fail],1)['status']=='nonlinearizable'
bad=copy.deepcopy(events);bad[0]=invoke('uncertain','cas',{'expected':0,'value':1})
cas=save('pending-cas-cannot-resurrect',bad)
assert cli('pending-cas-state',['check',cas],1)['status']=='nonlinearizable'
pending=save('all-optional',[invoke('u','write',{'value':1}),end('u','info'),invoke('p','write',{'value':2})])
all_optional=cli('all-pending-delete',['check',pending,'--max-states','0'])
assert all_optional['witness']['order']==[] and set(all_optional['witness']['dropped'])=={'u','p'}

sequential=save('same-time-ordered',[invoke('w','write',{'value':1}),end('w'),invoke('r','read',{}),end('r',result=0)],equal=True)
overlap=save('same-time-overlap',[invoke('w','write',{'value':1}),invoke('r','read',{}),end('r',result=0),end('w')],equal=True)
cli('equal-timestamps-real-time',['check',sequential],1)
cli('equal-timestamps-overlap',['check',overlap])
atomic_events=[invoke('ab','write_many',{'values':{'a':1,'b':1}}),
    invoke('bc','write_many',{'values':{'b':2,'c':2}}),
    invoke('d','read',{'key':'d'}),end('d',result=0),
    invoke('read','read_many',{'keys':['a','b','c']}),
    end('read',result={'a':1,'b':0,'c':2}),end('ab'),end('bc')]
initial={'a':0,'b':0,'c':0,'d':0,'untouched':37}
atomic=save('transitive-atomic-torn',atomic_events,'keyed-register',initial)
failed=cli('transitive-atomic',['check',atomic],1)
assert len(failed['partition']['groups'])==2
legal_events=copy.deepcopy(atomic_events);legal_events[5]['result']['b']=1
legal=save('transitive-atomic-legal',legal_events,'keyed-register',initial)
good=cli('transitive-legal',['check',legal,'--witness',WORK/'keyed-witness.json'])
assert len(good['partition']['groups'])==2 and good['witness']['final_state']['untouched']==37
cli('transitive-replay',['replay',WORK/'keyed-witness.json'])
assert cli('partition-off',['check',legal,'--no-memo','--partition','off'])['status']=='linearizable'

double=save('reviewer-double-cas',[invoke('first','cas',{'expected':0,'value':1}),
    invoke('second','cas',{'expected':0,'value':2}),end('first',result=True),end('second',result=True)])
cli('budget-unknown',['check',double,'--max-states','0','--witness',WORK/'stale.json'],2)
cli('no-certificate-replay',['replay',WORK/'stale.json'],3)
mini=cli('minimize',['minimize',double,'--output',WORK/'minimal.jsonl','--report',WORK/'minimal-report.json'])
assert mini['minimality']=='one_minimal' and mini['operations']==2
cli('reopen-minimum',['check',WORK/'minimal.jsonl'],1)
unfinished=cli('minimize-budget',['minimize',double,'--max-checks','1','--output',WORK/'incomplete.jsonl','--report',WORK/'incomplete-report.json'],2)
assert unfinished['minimality']=='incomplete'
assert read_history(WORK/'incomplete.jsonl').digest==read_history(double).digest
producer=save('causal-reduction-limit',[invoke('one','write',{'value':1}),end('one'),
    invoke('two','write',{'value':2}),end('two'),invoke('stale','read',{}),end('stale',result=1)])
limit=cli('minimize-producer-loss',['minimize',producer,'--output',WORK/'formal-only.jsonl','--report',WORK/'formal-only-report.json'])
assert limit['minimality']=='one_minimal' and limit['retained_ids']==['stale']

broken=copy.deepcopy(accepted['witness']);broken['order'][0]['result']='tampered'
(WORK/'tampered.json').write_text(json.dumps(broken))
cli('tampered-witness',['replay',WORK/'tampered.json'],3)
before=info.read_bytes();cli('input-clobber',['check',info,'--output',info],3);assert info.read_bytes()==before
malformed=WORK/'invalid.jsonl';malformed.write_text(info.read_text()+json.dumps({'type':'ok','id':'absent','client':'absent','time':99,'result':0})+'\n')
cli('invalid-history',['check',malformed],3)
cli('stale-analysis',['render',double,'--analysis',analysis,'--output',WORK/'must-not-render.svg'],3)
assert not (WORK/'must-not-render.svg').exists()

for kind in ('queue','set'):
    for implementation in ('locked','racy'):
        path=WORK/f'{kind}-{implementation}.jsonl'
        cli(f'record-{kind}-{implementation}',['record','--kind',kind,'--implementation',implementation,'--output',path])
        outcome=cli(f'check-{kind}-{implementation}',['check',path,'--output',WORK/f'{kind}-{implementation}.json'],int(implementation=='racy'))
        assert outcome['status']==('linearizable' if implementation=='locked' else 'nonlinearizable')

# Explicit opt-in and trusted-code replay boundary using a reviewer-owned model.
plugin=WORK/'reviewer_plugin.py'
plugin.write_text('from pathlib import Path\nimport os\nfrom history_witness.models import Model,Transition\nfrom history_witness.history import HistoryError\nPath(os.environ["REVIEW_PLUGIN_MARKER"]).write_text("factory module imported")\nclass Choice(Model):\n def validate(self,op):\n  if op.name not in ("choose","read") or op.args: raise HistoryError("unsupported operation")\n def transitions(self,state,op):\n  if op.name=="choose":\n   yield Transition(1,"picked")\n   yield Transition(2,"picked")\n  else: yield Transition(state,state)\ndef make_model(): return Choice()\n')
marker=WORK/'plugin-imported.txt'
if marker.exists():marker.unlink()
plugin_env=dict(ENV,PYTHONPATH=str(WORK),REVIEW_PLUGIN_MARKER=str(marker))
ph=save('plugin',[invoke('choose','choose',{}),end('choose',result='picked'),invoke('read','read',{}),end('read',result=2)],'python:reviewer_plugin:make_model')
cli('plugin-denied',['check',ph],3,env=plugin_env);assert not marker.exists()
pr=cli('plugin-opt-in',['check',ph,'--allow-plugin','--witness',WORK/'plugin-witness.json'],env=plugin_env)
assert marker.exists() and pr['witness']['order'][0]['state']==2
cli('plugin-replay-denied',['replay',WORK/'plugin-witness.json'],3,env=plugin_env)
assert cli('plugin-replay-opt-in',['replay',WORK/'plugin-witness.json','--allow-plugin'],env=plugin_env)['independent_builtin_evaluator'] is False

# Built-in replay must not call the production transition engine.
from history_witness.models import Register
original=Register.transitions
def fail_if_called(*_): raise AssertionError('search transition engine was used')
Register.transitions=fail_if_called
try: assert replay(accepted['witness'])['valid']
finally: Register.transitions=original

# A new independent exhaustive oracle for register histories, including fail,
# info and pending. It parses raw records and never calls production semantics.
def brute(records):
    calls={};responses={}
    for i,e in enumerate(records[1:]):
        (calls if e['type']=='invoke' else responses)[e['id']]=(i,e)
    complete=[o for o in calls if responses.get(o,(0,{}))[1].get('type') in ('ok','fail')]
    optional=[o for o in calls if o not in complete]
    for inclusion in itertools.product((False,True),repeat=len(optional)):
        selected=complete+[o for o,b in zip(optional,inclusion) if b]
        for order in itertools.permutations(selected):
            ranks={o:i for i,o in enumerate(order)}
            if any(responses[a][0]<calls[b][0] and ranks[a]>ranks[b] for a in complete for b in order):continue
            state=copy.deepcopy(records[0]['initial']);valid=True
            for oid in order:
                c=calls[oid][1];response=responses.get(oid,(0,{}))[1]
                if response.get('type')=='fail':continue
                if c['op']=='write':state=c['args']['value'];answer=None
                elif c['op']=='read':answer=state
                else:
                    answer=(type(state) is type(c['args']['expected']) and state==c['args']['expected'])
                    if answer:state=c['args']['value']
                if response.get('type')=='ok' and not (type(answer) is type(response['result']) and answer==response['result']):valid=False;break
            if valid:return True
    return False

rng=random.Random(12012026);matrix=[];counts={'linearizable':0,'nonlinearizable':0};checked=0
for index in range(96):
    records=[meta()];timed=[]
    for i in range(5):
        oid=f'o{i}';start=rng.randrange(8);finish=start+rng.randrange(1,6)
        op=rng.choice(['write','read','cas']);args={}
        if op!='read':args['value']=rng.randrange(3)
        if op=='cas':args['expected']=rng.randrange(3)
        timed.append({**invoke(oid,op,args),'time':start})
        status=rng.choice(['ok','ok','fail','info','pending'])
        if status!='pending':
            answer=None if op=='write' else rng.choice([False,True]) if op=='cas' else rng.randrange(3)
            timed.append({**end(oid,status,answer),'time':finish})
    timed.sort(key=lambda x:x['time']);records+=timed
    expected='linearizable' if brute(records) else 'nonlinearizable';counts[expected]+=1
    h=parse_records(records)
    for memo,part in [(False,'off'),(True,'off'),(True,'auto')]:
        got=check(h,Limits(seconds=5),memo=memo,partition=part)
        assert got['status']==expected,(index,memo,part,expected,got)
        if expected=='linearizable':assert replay(got['witness'])['valid']
        checked+=1
    flat=[records[0]]+[{**x,'time':17} for x in records[1:]]
    assert check(parse_records(flat),Limits(seconds=5))['status']==expected
    matrix.append({'case':index,'expected':expected,'records':records,'equal_time_metamorphism':True})
reduced=read_history(WORK/'minimal.jsonl');original=read_history(double)
retained=set(mini['retained_ids'])
assert list(reduced.records)==[r for r in original.records if r['type']=='meta' or r['id'] in retained]
assert not brute(list(reduced.records))
for op in reduced.operations:
    assert brute([r for r in reduced.records if r['type']=='meta' or r['id']!=op.id])
(HERE/'independent-matrix.json').write_text(json.dumps({'cases':matrix,'counts':counts,'search_comparisons':checked,'equal_time_checks':len(matrix)},indent=2)+'\n')

# Install the exact package from an isolated copy, no build writes in source.
package=WORK/'install-source';package.mkdir(exist_ok=True)
for name in ('pyproject.toml','LICENSE'):shutil.copy2(ROOT/name,package/name)
shutil.copytree(ROOT/'history_witness',package/'history_witness',dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
target=WORK/'installed'
run('offline-install',[sys.executable,'-B','-m','pip','install','--no-build-isolation','--no-deps','--no-compile','--target',target,package])
installed_env=dict(ENV,PYTHONPATH=str(target))
run('installed-help',[target/'bin/history-witness','--help'],cwd=WORK,env=installed_env)
run('installed-check',[target/'bin/history-witness','check',info,'--witness',WORK/'installed-witness.json'],cwd=WORK,env=installed_env)
run('installed-replay',[target/'bin/history-witness','replay',WORK/'installed-witness.json'],cwd=WORK,env=installed_env)
shutil.rmtree(package);shutil.rmtree(target)
(HERE/'assertions.json').write_text(json.dumps({'all_workflow_assertions_passed':True,'commands_completed':len(commands),
    'oracle_cases':96,'oracle_search_comparisons':checked,'oracle_verdict_counts':counts,
    'equal_time_metamorphic_checks':96,'independent_builtin_replay_does_not_use_model_transitions':True,
    'known_open_finding':'P12-SYS-001: recorder mutable-reference aliasing; separate probe'},indent=2)+'\n')
print(json.dumps({'commands':len(commands),'oracle_cases':96,'oracle_search_comparisons':checked,'counts':counts}))
