from pathlib import Path
from itertools import product
from collections import deque
import sys,json,subprocess,tempfile,os,resource,signal,random,copy
root=Path(sys.argv[1]).resolve();old=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else None
sys.path.insert(0,str(root/'src'));import solve,check
def cli(program,*args,preexec_fn=None):
 p=subprocess.run([sys.executable,'-B',program,*args],cwd=root,text=True,capture_output=True,preexec_fn=preexec_fn);return p.returncode,(p.stdout+p.stderr).strip()
def oracle(widths,wires,start):
 # Read the sequence of unlocked flips from an explicit mechanical chain; the
 # width-five ladder is generated independently by 1-based transition indices.
 chains=[]
 for w in widths:
  line=[0]
  for j in range(1,2**w):line.append(line[-1]^(j&-j))
  moves={}
  for a,b in zip(line,line[1:]):
   ring=(a^b).bit_length();moves[a,ring]=b;moves[b,ring]=a
  chains.append(moves)
 d={start:0};q=deque([start])
 while q:
  s=q.popleft()
  for ends in wires:
   nxt=tuple(c.get((v,k)) if k else v for c,k,v in zip(chains,ends,s))
   if None not in nxt and nxt not in d:d[nxt]=d[s]+1;q.append(nxt)
 return d
with tempfile.TemporaryDirectory() as tmp:
 folder=Path(tmp);board=folder/'fixture.json';board.write_bytes((root/'examples/three.json').read_bytes());before=board.read_bytes();dest=folder/'old-proof';dest.write_bytes(b'old evidence')
 symlink=folder/'soft';hardlink=folder/'hard';symlink.symlink_to(board);os.link(board,hardlink)
 for path in (board,symlink,hardlink):
  code,out=cli('src/solve.py',board,'--out',path);assert code==2 and board.read_bytes()==before;print('same input protected',path.name,code)
 def small():
  signal.signal(signal.SIGXFSZ,signal.SIG_IGN);resource.setrlimit(resource.RLIMIT_FSIZE,(320,320))
 code,out=cli('src/solve.py',board,'--out',dest,preexec_fn=small)
 assert code==2 and dest.read_bytes()==b'old evidence' and not list(folder.glob('.rings-*'));print('actual short write',code,out,'prior bytes intact')
 code,out=cli('src/solve.py',board,'--out',dest);assert code==0 and cli('src/check.py',board,dest)[0]==0
 for file in (root/'demo').glob('*.json'):
  if '-pairs' not in file.stem:
   example=root/'examples'/(file.stem+'.json'); assert cli('src/check.py',example,file)[0]==0
   if old:assert cli(old/'src/check.py',example,file)[0]==0
 if old:assert cli(old/'src/check.py',board,root/'demo/three-pairs.json')[0]==2
 for name,cap,heur in [('three',500,'rank'),('three',500,'pairs'),('long',3500,'rank'),('long',3500,'pairs'),('long',5000,'rank'),('sealed',0,'pairs'),('parity',100,'pairs')]:
  board=root/'examples'/(name+'.json')
  code,out=cli('src/solve.py',board,'--heuristic',heur,'--total-limit',str(cap),'--out',dest)
  e=json.loads(dest.read_text());work=e['expanded']+e.get('abstract_expanded',0);assert work<=cap
  assert cli('src/check.py',board,dest)[0]==(2 if code==3 else 0)
  print(name,cap,heur,e['status'],e.get('distance'),e.get('start_bound'),work,e['expanded'],e.get('abstract_expanded',0))
  if name=='long':
   assert (e['status'],e.get('distance'))==(('budget',None) if cap==3500 and heur=='rank' else ('shortest',61))
   d=json.loads(board.read_text());assert oracle(d['rows'],d['latches'].values(),tuple(int(x,2) for x in d['start']))[tuple(int(x,2) for x in d['goal'])]==61
 bad=json.loads((root/'demo/sealed-pairs.json').read_text());bad['goal_closure'].pop();dest.write_text(json.dumps(bad))
 code,out=cli('src/check.py',root/'examples/sealed.json',dest);assert code==2;print('projected cut tamper',out)
 bad=json.loads((root/'demo/three-pairs.json').read_text());bad['pair_rows'].append(bad['pair_rows'][0]);dest.write_text(json.dumps(bad));assert cli('src/check.py',root/'examples/three.json',dest)[0]==2
r=random.Random(314159);stats={'origins':0,'runs':0,'stronger':0,'projection_unreachable':0,'budget':0,'nontrivial_infinite_only_in_full':0}
for widths,wcount in [([1,1,1],127),([2,2,1],65)]:
 states=list(product(*(range(2**w) for w in widths)));rods=list(product(*(range(w+1) for w in widths)))[1:]
 for j in range(wcount):
  wires=([wire for i,wire in enumerate(rods) if (j+1)>>i&1] if widths==[1,1,1] else r.sample(rods,r.randrange(1,len(rods)+1)))
  targets=states if widths==[1,1,1] else r.sample(states,4)
  for goal in targets:
   truth=oracle(widths,wires,goal)
   for start in states:
    stats['origins']+=1
    def labels(s):return [f'{v:0{w}b}' for v,w in zip(s,widths)]
    raw=dict(title='r',rows=widths,latches={str(i):list(e) for i,e in enumerate(wires)},start=labels(start),goal=labels(goal))
    b=solve.Board.parse(raw)
    for cap in (0,5,200000):
     result=solve.search(b,200000,heuristic='pairs',pair_budget=85,total_limit=cap)
     stats['runs']+=1
     assert result['expanded']+result.get('abstract_expanded',0)<=cap
     tag=result['status']
     if start in truth and 'start_bound' in result:
      assert result['rank_start_bound']<=result['start_bound']<=truth[start]
      if cap==200000 and result['rank_start_bound']<result['start_bound']:stats['stronger']+=1
     if tag=='budget':
      assert cap<200000
      if start in truth:assert result['frontier_lower_bound']<=truth[start]
      stats['budget']+=1
     else:
      assert (tag=='shortest')==(start in truth)
      if tag=='shortest':assert result['distance']==truth[start]
      else:
       if cap==200000:stats['projection_unreachable' if 'projected_rows' in result else 'nontrivial_infinite_only_in_full']+=1
      check.verify(raw,result)
print('independent mixed-width projected/full results',stats)
