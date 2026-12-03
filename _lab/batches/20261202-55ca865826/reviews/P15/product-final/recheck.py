"""Run from the frozen Contingent Clock project root."""
from pathlib import Path
from subprocess import run
import copy,json,sys,tempfile
def cli(*args,rc=0):
    r=run([sys.executable,'clock.py',*map(str,args)],capture_output=True,text=True)
    assert r.returncode==rc,(r.returncode,r.stderr,r.stdout)
    return r.stderr.strip() if rc else json.loads(r.stdout)
def save(path,data):
    path.write_text(json.dumps(data));return path
out={}
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp); events=list('ABCDE')
    net=save(root/'one.json',{'name':'single-world','horizon':15,'controls':events,'links':[],'rules':[{'id':'start'+e,'from':'Z','to':e,'min':0,'max':0} for e in events]})
    report=cli('check',net,'--schedule-budget',1048576);pol=save(root/'policy.json',report)
    assert report['status']=='CONTROLLABLE'
    a=cli('replay',net,pol,'--all','--replay-budget',16); b=cli('replay',net,pol,'--durations','{}','--replay-budget',16)
    assert a==b and a['verified']==1 and a['required_steps']==16
    low=cli('replay',net,pol,'--all','--replay-budget',15);assert low['verified']==0 and low['status']=='UNKNOWN'
    out['old_counterexample']={'schedule_checks':report['schedule_checks_required'],'scope':a['runs'][0]['times'],'required_steps':a['required_steps'],'equal_replays':True,'budget15':low}
    p=root/'negative.json';bad=root/'changed.json'; bnet='examples/before.json'
    negative=cli('check',bnet);save(p,negative);v=cli('verify-counter',bnet,p)
    assert v['worlds']==5 and v['decision_nodes']==2 and v['failure_leaves']==3
    out['counter_reopened']=v
    wrong=copy.deepcopy(negative);wrong['counterstrategy']['every_action_loses'][0]['then']['every_action_loses'].pop()
    out['pruned']=cli('verify-counter',bnet,save(bad,wrong),rc=2)
    wrong=copy.deepcopy(negative);wrong['counterstrategy']['every_action_loses'][0]['then']['every_action_loses'][0]['no_completion_in']['Ready']=3
    out['false_leaf']=cli('verify-counter',bnet,save(bad,wrong),rc=2)
    weak=cli('check','examples/horizon.json');row=next(r for r in weak['scenarios'] if r['witness'])
    weak['counterstrategy']['infeasible_scenario']=row;out['false_impossible_world']=cli('verify-counter','examples/horizon.json',save(bad,weak),rc=2)
    vlow=cli('verify-counter',bnet,p,'--verify-budget',0);assert vlow['status']=='UNKNOWN';out['counter_budget0']=vlow
    mult='examples/two_stage.json'; policy=cli('check',mult);tree=save(root/'two.policy',policy); g=cli('compact',mult,tree);graph=save(root/'two.graph',g)
    rt=cli('replay',mult,tree,'--all');rg=cli('replay',mult,graph,'--all')
    assert rt==rg and rt['verified']==12
    for row in rg['runs']:
        w=row['durations']; t=row['times'];assert t['Start']==1 and t['Ready']==1+w['Ready'] and t['Sound']==t['Ready']+w['Sound'] and t['Badge']==w['Badge'] and t['Curtain']==t['Sound']+1
    out['two_stage']={'worlds':rg['verified'],'ticks':rg['required_steps'],'compression':g['compression'],'equal_all_traces':True}
    wrong=copy.deepcopy(g);gg=wrong['policy_graph'];gg['nodes'][gg['root']]['branches'][0]['next']=gg['root']
    out['cycle']=cli('replay',mult,save(bad,wrong),'--all',rc=2)
    anet='examples/after.json'; graph=cli('compact',anet,'demo/after.policy.json');fp=save(root/'ready.graph',graph)
    r=run([sys.executable,'clock.py','dispatch',anet,str(fp),'--observations','demo/ready4.jsonl'],capture_output=True,text=True,check=True);out['live_ready4']=json.loads(r.stdout.splitlines()[-1])
    assert out['live_ready4']=={'finished':{'Z':0,'Ready':4,'Curtain':5}}
print(json.dumps(out,indent=2))
