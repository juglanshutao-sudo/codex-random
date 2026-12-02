"""Fresh post-loss independent rerun; no vanished output is reconstructed.

Expected closures use Warshall and expected failures use direct sequential
register evaluation, not production search/models/constraint traversal.
"""
from pathlib import Path
import copy, hashlib, json, os, platform, random, shutil, subprocess, sys
import xml.etree.ElementTree as ET

HERE=Path(__file__).resolve().parent;PROJECT=HERE.parents[2]
CODE,RUN=HERE/'code',HERE/'run';OLD=HERE.parent/'systems-v1-evidence/run'
ENV=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(HERE/'tmp'))
COMMANDS,ASSERTIONS=[],[]

def save(name,value): (HERE/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
def require(name,condition,detail=None):
    ASSERTIONS.append({'name':name,'passed':bool(condition),'detail':detail});save('assertions.json',ASSERTIONS)
    assert condition,(name,detail)
def command(label,argv,expected=0,cwd=CODE,env=ENV):
    p=subprocess.run(list(map(str,argv)),cwd=cwd,env=env,text=True,capture_output=True)
    row=dict(label=label,argv=list(map(str,argv)),cwd=str(cwd),exit_code=p.returncode,expected_exit_code=expected,stdout=p.stdout,stderr=p.stderr)
    COMMANDS.append(row);save('commands.json',COMMANDS);assert p.returncode==expected,row
    print(label,p.returncode,flush=True)
    try:return json.loads(p.stdout or p.stderr)
    except ValueError:return p.stdout
def cli(label,*args,expected=0,env=ENV):return command(label,[sys.executable,'-B','-m','history_witness',*args],expected,env=env)
def reduce_cli(label,history,dependencies=None,extra=(),expected=0,env=ENV):
    h,r,d=[RUN/(label+suffix) for suffix in ('.jsonl','.report.json','.dependencies.json')]
    argv=['minimize',history,'--output',h,'--report',r]
    if dependencies:argv+=['--dependencies',dependencies,'--output-dependencies',d]
    return cli(label,*argv,*extra,expected=expected,env=env),h,r,d

def independent_matrix(parse_records,DependencyGraph,minimize,verify_reduction,check):
    spec=[('a','write',1),('b','write',2),('r','read',1),('c','write',1),('z','read',0)]
    ids=[o[0] for o in spec]
    records=[{'type':'meta','format':'history-witness/v1','model':'cas-register','initial':0,'clock':'logical'}]
    for i,(oid,name,value) in enumerate(spec):
        records += [{'type':'invoke','id':oid,'client':oid,'time':2*i,'op':name,'args':{'value':value} if name=='write' else {}},
                    {'type':'ok','id':oid,'client':oid,'time':2*i+1,'result':None if name=='write' else value}]
    h=parse_records(records);h.write(RUN/'five-op-history.jsonl')
    def legal(retained):
        state=0
        for oid,name,value in spec:
            if oid not in retained:continue
            if name=='write':state=value
            elif state!=value:return False
        return True
    subsets=[{ids[i] for i in range(5) if mask&(1<<i)} for mask in range(32)]
    truth=[]
    for subset in subsets:
        expected='linearizable' if legal(subset) else 'nonlinearizable';actual=check(h.subset(subset))['status']
        assert actual==expected;truth.append({'retained':sorted(subset),'expected':expected,'actual':actual})
    mappings=[{}, {'b':['a'],'r':['b'],'c':['r'],'z':['c']}, {'b':['a'],'r':['a'],'z':['b','r']},
              {'a':['b'],'b':['r'],'r':['a'],'z':['c']}, {'a':['z'],'b':['c'],'r':['z']}]
    rng=random.Random(122324)
    for _ in range(8):mappings.append({oid:[p for p in ids if p!=oid and rng.random()<.27] for oid in ids})
    graph_results=[];total_closed=total_comparisons=0
    for n,mapping in enumerate(mappings):
        document={'format':'history-witness-dependencies/v1','history_sha256':h.digest,'requires':mapping}
        graph=DependencyGraph(h,document)
        reach=[[b in mapping.get(a,[]) for b in ids] for a in ids]
        for k in range(5):
            for i in range(5):
                for j in range(5):reach[i][j]=reach[i][j] or(reach[i][k] and reach[k][j])
        def closed(retained):return all(not reach[i][j] or ids[j] in retained for i in range(5) if ids[i] in retained for j in range(5))
        def remove(root,retained):return {oid for i,oid in enumerate(ids) if oid in retained and(oid==root or reach[i][ids.index(root)])}
        audit=[]
        for retained in subsets:
            if not closed(retained):continue
            total_closed+=1
            for root in sorted(retained):
                expected=remove(root,retained);actual=graph.removal(root,retained)
                assert actual==expected and closed(retained-actual)
                total_comparisons+=1;audit.append({'retained':sorted(retained),'root':root,'expected':sorted(expected),'actual':sorted(actual)})
        report,reduced=minimize(h,dependencies=document);retained={o.id for o in reduced.operations}
        assert closed(retained) and not legal(retained) and report['minimality']=='dependency_closed_one_minimal'
        assert reduced.digest==h.subset(retained).digest
        for root in retained:assert legal(retained-remove(root,retained))
        verification=verify_reduction(h,reduced,report,dependencies=document);assert verification['valid']
        graph_results.append({'graph':n,'declaration':document,'reachability':reach,'closure_audit':audit,'report':report,'verification':verification})
    report,reduced=minimize(h);minimum=min(len(s) for s in subsets if not legal(s))
    require('local-is-not-global',len(reduced.operations)==2 and minimum==1,{'retained':report['retained_ids'],'global_failing_singletons':[sorted(s) for s in subsets if len(s)==1 and not legal(s)]})
    require('local-claim-honest',report['claims_global_minimum'] is False and report['claims_causal_replay'] is False)
    save('independent-matrix.json',{'seed':122324,'graph_count':len(mappings),'closed_subsets':total_closed,'root_comparisons':total_comparisons,
        'oracle':'Boolean Warshall plus direct unique real-time sequential register evaluation','history':records,'subhistory_truth':truth,
        'graphs':graph_results,'local_formal_report':report,'global_minimum_cardinality':minimum})
    require('independent-matrix-complete',True,{'graphs':len(mappings),'closed_subsets':total_closed,'root_comparisons':total_comparisons,'classified_subhistories':32})

def recorder_boundaries(Recorder,HistoryError,check):
    initial={'nested':[0]};r=Recorder('cas-register',initial);initial['nested'].append(9)
    response={'nested':[0]};returned=r.call('reader','read',{},lambda:response);old=r.history();digest=old.digest
    require('return-identity',returned is response)
    view=r.events;view[0]['initial']['nested'].append(99);response['nested'].append(1);old.records[-1]['result']['nested'].append(2)
    require('detached-returned-views',r.history().digest==digest)
    old=r.history();r.call('writer','write',{'value':2},lambda:None);require('later-calls-do-not-edit-old-history',old.digest==digest and len(old.operations)==1)
    rejected=Recorder('cas-register',0);called=[]
    try:rejected.call('invalid','write',{'value':object()},lambda:called.append(1))
    except HistoryError:pass
    else:raise AssertionError('invalid input accepted')
    require('invalid-args-before-function',not called and len(rejected.events)==1)
    uncertain=Recorder('cas-register',0);state=[0]
    def executed():state[0]=1;return object()
    try:uncertain.call('writer','write',{'value':1},executed)
    except HistoryError:pass
    else:raise AssertionError('non-JSON response accepted')
    uncertain.call('observer','read',{},lambda:state[0]);h=uncertain.history();h.write(RUN/'unrecordable-response.jsonl')
    require('already-executed-is-info',h.operations[0].status=='info' and h.operations[0].pending)
    require('info-effect-explains-read',check(h)['status']=='linearizable')
    save('recorder-boundaries.json',{'captured_digest':digest,'invalid_args_function_calls':called,'actual_state':state[0],'records':list(h.records)})

def main():
    assert not RUN.exists();RUN.mkdir();(HERE/'tmp').mkdir(exist_ok=True)
    copied=[]
    for item in json.loads((HERE/'source-binding.json').read_text())['files']:
        name=item['path']
        if name.startswith(('history_witness/','examples/')) or name in {'README.md','LICENSE','pyproject.toml'}:
            data=(PROJECT/name).read_bytes();assert hashlib.sha256(data).hexdigest()==item['sha256'],name
            target=CODE/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data);copied.append(item)
    save('copied-files.json',copied);save('runtime.json',{'python':sys.version,'platform':platform.platform()})
    sys.path.insert(0,str(CODE))
    from history_witness.history import read_history,parse_records,HistoryError
    from history_witness.dependencies import DependencyGraph
    from history_witness.reduce import minimize,verify_reduction
    from history_witness.record import Recorder
    from history_witness.search import check
    command('targeted-dependency-recorder-tests',[sys.executable,'-B','-m','unittest','test_dependencies','test_record_snapshot','-v'],
            cwd=PROJECT,env=dict(ENV,PYTHONPATH=str(PROJECT/'tests')+os.pathsep+str(PROJECT)))
    original=RUN/'original.jsonl';original.write_bytes((OLD/'causal-reduction-limit.jsonl').read_bytes());h=read_history(original)
    document={'format':'history-witness-dependencies/v1','history_sha256':h.digest,'requires':{'stale':['one','two']}}
    deps=RUN/'input-dependencies.json';deps.write_text(json.dumps(document))
    formal,fh,fr,_=reduce_cli('formal',original);require('formal-one-read',formal['retained_ids']==['stale'])
    result=cli('verify-formal','verify-reduction',original,fh,fr);require('formal-rechecked',result['valid'] and result['checks']==2)
    closed,ch,cr,cd=reduce_cli('closed',original,deps);require('closed-keeps-explanation',closed['retained_ids']==['one','two','stale'])
    result=cli('verify-closed','verify-reduction',original,ch,cr,'--dependencies',deps);require('closed-all-trials-rechecked',result['valid'] and result['checks']==4)
    _,rh,rr,rd=reduce_cli('reopened',ch,cd);cli('verify-reopened','verify-reduction',ch,rh,rr,'--dependencies',cd)
    require('projected-dependencies-reusable',read_history(rh).digest==read_history(ch).digest and json.loads(rd.read_text())==json.loads(cd.read_text()))
    cli('render-closed','check',ch,'--svg',RUN/'closed.svg',expected=1);require('actual-SVG-export',ET.parse(RUN/'closed.svg').getroot().tag.endswith('svg'))
    cycle={**document,'requires':{'one':['stale'],'two':['one'],'stale':['two']}};cy=RUN/'input-cycle.json';cy.write_text(json.dumps(cycle))
    report,cyh,cyr,_=reduce_cli('cycle-two-checks',original,cy,extra=('--max-checks','2'))
    require('cycle-exact-budget',report['minimality']=='dependency_closed_one_minimal' and report['checks']==2 and report['final_trials'][0]['roots']==['one','two','stale'])
    cli('verify-cycle-two-checks','verify-reduction',original,cyh,cyr,'--max-checks','2')
    result=cli('verify-cycle-one-check','verify-reduction',original,cyh,cyr,'--max-checks','1',expected=2);require('verify-unknown-is-null',result['status']=='unknown' and result['valid'] is None)
    report,ih,ir,_=reduce_cli('cycle-incomplete',original,cy,extra=('--max-checks','1'),expected=2)
    require('unknown-not-deleted',report['minimality']=='incomplete' and report['retained_ids']==['one','two','stale'])
    result=cli('verify-incomplete','verify-reduction',original,ih,ir,'--max-checks','1');require('incomplete-not-upgraded',result['verified_claim']=='failing_closed_subhistory')
    invalids={'unknown':{**document,'requires':{'stale':['missing']}},'self':{**document,'requires':{'stale':['stale']}},
        'duplicate':{**document,'requires':{'stale':['one','one']}},'wrong-type':{**document,'requires':{'stale':'one'}},
        'stale':{**document,'history_sha256':'0'*64},'extra':{**document,'extra':True}}
    initial=original.read_bytes()
    for name,doc in invalids.items():
        path=RUN/('input-invalid-'+name+'.json');path.write_text(json.dumps(doc));before=path.read_bytes()
        _,a,b,c=reduce_cli('invalid-'+name,original,path,expected=3)
        require('invalid-'+name+'-no-write',not a.exists() and not b.exists() and not c.exists() and path.read_bytes()==before and original.read_bytes()==initial)
    cli('input-output-collision','minimize',original,'--output',original,'--report',RUN/'collision.json',expected=3);require('collision-input-preserved',original.read_bytes()==initial)
    _,sh,sr,sd=reduce_cli('stale-output',original,deps)
    result,_,_,_=reduce_cli('stale-output',original,deps,extra=('--max-states','0'),expected=2)
    require('unknown-overwrites-stale-success',result['status']=='unknown' and json.loads(sh.read_text())['format']=='history-witness-no-reduced-history/v1' and json.loads(sd.read_text())['format']=='history-witness-no-dependencies/v1')
    omitted=copy.deepcopy(closed);omitted['final_trials'].pop();op=RUN/'omitted.json';op.write_text(json.dumps(omitted))
    result=cli('omitted-trial-rejected','verify-reduction',original,ch,op,expected=3);require('all-trials-required','omits or duplicates' in result['error'])
    false=copy.deepcopy(formal);false.update(reduced_sha256=h.digest,operations=3,retained_ids=['one','two','stale'],final_trials=[])
    for oid in false['retained_ids']:
        candidate=h.subset(x for x in false['retained_ids'] if x!=oid)
        false['final_trials'].append({'roots':[oid],'removed_ids':[oid],'candidate_sha256':candidate.digest,'candidate_operations':len(candidate.operations),'status':'linearizable','reason':'fabricated success'})
    fp=RUN/'false-minimality.json';fp.write_text(json.dumps(false))
    result=cli('false-semantics-rejected','verify-reduction',original,original,fp,expected=3);require('actual-reexecution-disproves-lie','claimed minimality is false' in result['error'],result)
    changed=copy.deepcopy(list(h.records));changed[1]['time']=1;changed=parse_records(changed);changed.write(RUN/'changed.jsonl')
    altered=copy.deepcopy(closed);altered['reduced_sha256']=changed.digest;(RUN/'changed.report.json').write_text(json.dumps(altered))
    result=cli('changed-event-rejected','verify-reduction',original,RUN/'changed.jsonl',RUN/'changed.report.json',expected=3);require('exact-original-events-required','exact declared original event subsequence' in result['error'])
    plugin=RUN/'review_plugin.py';marker=RUN/'plugin-imported.txt'
    plugin.write_text('from pathlib import Path\nfrom history_witness.models import Register\nPath(__file__).with_name("plugin-imported.txt").write_text("imported")\ndef make_model():\n    return Register()\n')
    plugin_records=copy.deepcopy(list(h.records));plugin_records[0]['model']='python:review_plugin:make_model';ph=RUN/'plugin.jsonl';parse_records(plugin_records).write(ph)
    penv=dict(ENV,PYTHONPATH=str(RUN)+os.pathsep+str(CODE))
    reduce_cli('plugin-denied',ph,expected=3,env=penv);require('minimize-plugin-gate',not marker.exists())
    _,pout,prep,_=reduce_cli('plugin-allowed',ph,extra=('--allow-plugin',),env=penv);require('explicit-plugin-executes',marker.exists());marker.unlink()
    cli('verify-plugin-denied','verify-reduction',ph,pout,prep,expected=3,env=penv);require('verify-plugin-gate',not marker.exists())
    cli('verify-plugin-allowed','verify-reduction',ph,pout,prep,'--allow-plugin',env=penv)
    for name,code in [('late-info-effect',0),('guaranteed-no-effect',1),('transitive-atomic-legal',0)]:cli('retained-'+name,'check',OLD/(name+'.jsonl'),expected=code)
    cli('retained-witness-replay','replay',OLD/'keyed-witness.json')
    for mode in ('locked','racy'):
        path=RUN/('recorded-'+mode+'.jsonl');witness=RUN/('recorded-'+mode+'.witness.json')
        cli('record-'+mode,'record','--kind','cas','--implementation',mode,'--output',path)
        cli('check-recorded-'+mode,'check',path,'--witness',witness,expected=0 if mode=='locked' else 1)
    cli('replay-new-record','replay',RUN/'recorded-locked.witness.json')
    recorder_boundaries(Recorder,HistoryError,check);independent_matrix(parse_records,DependencyGraph,minimize,verify_reduction,check)
    installed=HERE/'installed'
    command('offline-install',[sys.executable,'-m','pip','install','--no-build-isolation','--no-deps','--no-cache-dir','--target',installed,CODE])
    result=command('installed-verify',[installed/'bin/history-witness','verify-reduction',original,ch,cr,'--dependencies',deps],cwd=RUN,env=dict(ENV,PYTHONPATH=str(installed)))
    require('installed-reopens-verifies',result['valid'])
    location=command('installed-import',[sys.executable,'-B','-c','import history_witness;print(history_witness.__file__)'],cwd=RUN,env=dict(ENV,PYTHONPATH=str(installed)))
    require('installed-isolated',location.strip().startswith(str(installed)))
    save('summary.json',{'execution':'fresh post-filesystem-loss rerun','commands':len(COMMANDS),'assertions':len(ASSERTIONS),'all_passed':all(x['passed'] for x in ASSERTIONS)})
    shutil.rmtree(installed);shutil.rmtree(CODE);print('ALL CURRENT REVIEW CHECKS PASSED',flush=True)

if __name__=='__main__':main()
