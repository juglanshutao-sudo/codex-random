"""Independent V3: old behavior, shortest-distance equations, real exports."""
import copy,json,os,random,shutil,subprocess,sys
from pathlib import Path
E=Path(__file__).resolve().parent;R=E.parents[2];W=E/'run';W.mkdir(exist_ok=True)
ENV=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(E/'tmp'))
commands=[]
def run(name,args,code=0,cwd=R,env=ENV):
 p=subprocess.run(list(map(str,args)),cwd=cwd,env=env,capture_output=True,text=True,timeout=90)
 (E/f'{name}.stdout.txt').write_text(p.stdout);(E/f'{name}.stderr.txt').write_text(p.stderr)
 commands.append(dict(name=name,argv=list(map(str,args)),cwd=str(cwd),exit_code=p.returncode,expected=code,stdout=f'{name}.stdout.txt',stderr=f'{name}.stderr.txt'))
 (E/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
 assert p.returncode==code,(name,p.returncode,p.stdout[-1000:],p.stderr[-1000:])
 return p
def cli(name,args,code=0):return run(name,[sys.executable,'-B','-m','borrow_lens',*args],code)
def semantic(report):
 r=copy.deepcopy(report);r.pop('version',None);r['static'].pop('explanation_failures',None)
 for d in r['static']['diagnostics']:d.pop('why_live',None)
 return r
old=R/'docs/reviews/systems-v1-evidence'
compat=[]
for name,expected in [('unreachable-use',0),('syntactic-future',1),('rebind-and-move',0),('move-live-loan',1),('move-after-last-use',0),('drop-is-use',1)]:
 new=json.loads(cli('compat-'+name,['analyze',old/'run'/f'{name}.own','--format','json'],expected).stdout)
 before=json.loads((old/f'{name}.stdout.txt').read_text())
 assert semantic(new)==semantic(before),name
 compat.append(name)
cli('old-witness-replay',['replay',old/'run/parcel.own',old/'run/witnesses/W001.json'])
for case,code in [('loop_conflict',1),('why_live_may',1),('syntactic_future',1),('last_use',0)]:
 p=R/'examples'/f'{case}.own';args=['analyze',p,'--format','json','--output',W/f'{case}.json','--dot',W/f'{case}.dot','--witness-dir',W/f'{case}-witnesses','--force']
 if case!='last_use':args+=['--dot-focus','D001']
 cli('export-'+case,args,code)
 result=json.loads((W/f'{case}.json').read_text())
 for d in result['static']['diagnostics']:
  if 'why_live' in d:
   why=d['why_live'];assert why['execution_witness'] is False and why['branch_feasibility']=='not_checked'
   assert why['edge_count']==len(why['node_path'])-1
 if case=='why_live_may':assert result['status']=='static_may_only' and not result['concrete']['witnesses']
 if case=='loop_conflict':
  assert result['static']['diagnostics'][0]['why_live']['node_path']==[5,6,3]
  why_path=W/'explanation-only.json';why_path.write_text(json.dumps(result['static']['diagnostics'][0]['why_live']))
  cli('explanation-not-witness',['replay',p,why_path],2)
  cli('new-witness-replay',['replay',p,W/'loop_conflict-witnesses/W001.json'])
cli('focus-invalid',['analyze','examples/loop_conflict.own','--dot',W/'must-not-exist.dot','--dot-focus','D999'],2)
assert not (W/'must-not-exist.dot').exists()
budget=json.loads(cli('budget',['analyze','examples/loop_conflict.own','--max-steps','1','--format','json'],3).stdout)
assert budget['static']['diagnostics'][0]['why_live']['node_path']==[5,6,3] and not budget['concrete']['complete']
lex=json.loads(cli('lexical',['analyze','examples/last_use.own','--lifetime','lexical','--format','json'],1).stdout)
assert all(d['why_live']['node_path']==[] and d['why_live']['kind']=='lexical_binding' for d in lex['static']['diagnostics'] if d['code']=='BL004')
run('unit-tests',[sys.executable,'-B','-m','unittest','discover','-s','tests','-v'])

sys.path.insert(0,str(R))
from borrow_lens.model import parse
from borrow_lens.explanations import shortest_future_use
# Independent shortest-distance oracle: solve Bellman distance equations, not BFS
# or the author's exhaustive-path code. A rebind is an absorbing non-goal.
rng=random.Random(102323);queries=0;positive=0;programs=[]
for case in range(48):
 text='owner x\nowner y\nref r\nref s\ninput g\nentry b0\n'
 for b in range(8):
  operation=rng.choice(['use x','use r','write s','drop r','borrow r = &x','borrow s = &y'])
  term=f'branch g ? b{rng.randrange(8)} : b{rng.randrange(8)}' if rng.random()<.65 else ('return' if rng.random()<.25 else f'jump b{rng.randrange(8)}')
  text+=f'b{b}:\n{operation}\n{term}\n'
 p=parse(text,f'reviewer-{case}.own');programs.append(text);n=len(p.instructions);inf=n+1
 for reference in p.references:
  goal=lambda i:p.instructions[i].op in {'use','write','drop'} and p.instructions[i].args[0]==reference
  kill=lambda i:p.instructions[i].op=='borrow' and p.instructions[i].args[0]==reference
  distance=[0 if goal(i) else inf for i in range(n)]
  for _ in range(n):
   updated=[0 if goal(i) else inf if kill(i) else min([inf]+[min(inf,1+distance[j]) for j in p.successors[i]]) for i in range(n)]
   if updated==distance:break
   distance=updated
  for start in range(n):
   path=shortest_future_use(p,start,reference);queries+=1
   if distance[start]==inf:assert path is None
   else:
    positive+=1;assert path[0]==start and goal(path[-1]) and len(path)-1==distance[start]
    assert len(set(path))==len(path)
    assert all(b in p.successors[a] and not kill(a) and not goal(a) for a,b in zip(path,path[1:]))
(E/'distance-oracle.json').write_text(json.dumps(dict(seed=102323,programs=programs,queries=queries,positive=positive,negative=queries-positive),indent=2)+'\n')
# New installed version's exports exercise the additive CLI behavior.
src=W/'install-source';src.mkdir(exist_ok=True)
for f in ['README.md','LICENSE','pyproject.toml']:shutil.copy2(R/f,src/f)
shutil.copytree(R/'borrow_lens',src/'borrow_lens',dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
target=W/'installed'
run('install',[sys.executable,'-B','-m','pip','install','--no-build-isolation','--no-deps','--no-compile','--target',target,src])
env=dict(ENV,PYTHONPATH=str(target))
run('installed-why-live',[target/'bin/borrow-lens','analyze',R/'examples/loop_conflict.own','--dot',W/'installed.dot','--dot-focus','D001'],1,cwd=W,env=env)
shutil.rmtree(src);shutil.rmtree(target)
(E/'assertions.json').write_text(json.dumps(dict(passed=True,commands=len(commands),old_semantic_cases_identical=compat,independent_distance_queries=queries),indent=2)+'\n')
print(json.dumps(dict(passed=True,commands=len(commands),distance_queries=queries)))
