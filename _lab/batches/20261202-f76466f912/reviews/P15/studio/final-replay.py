"""Run in the frozen cycle-tempo project; no optional dependencies."""
from fractions import Fraction
from itertools import product
from pathlib import Path
import json, os, subprocess, sys, tempfile
sys.path.insert(0,str(Path.cwd()))
from graph_model import parse_graph
from solver import solve
from bottlenecks import critical_families,edge_budget
from proof import verify_budget

ends=((0,1),(1,2),(2,0),(0,1),(1,0),(2,2))
# Complete list of simple cycles on this directed multigraph.
circuits=((0,1,2),(3,1,2),(0,4),(3,4),(5,))
for weights in product([-5,0,3],repeat=6):
 rows=[{'id':str(i),'from':str(u),'to':str(v),'weight':w} for i,((u,v),w) in enumerate(zip(ends,weights))]
 graph=parse_graph({'nodes':['0','1','2'],'edges':rows});cert=solve(graph)
 totals=[sum(weights[i] for i in cycle) for cycle in circuits]
 means=[Fraction(t,len(c)) for t,c in zip(totals,circuits)]
 best=max(means)
 # Critical components are the connected clusters formed by maximising cycles.
 groups=[]
 for cycle,m in zip(circuits,means):
  if m!=best:continue
  vertices={ends[i][0] for i in cycle};edges=set(cycle);remaining=[]
  for vs,es in groups:
   if vs & vertices:vertices|=vs; edges|=es
   else:remaining.append((vs,es))
  groups=[*remaining,(vertices,edges)]
 expected={frozenset(map(str,es)) for vs,es in groups}
 families=critical_families(graph,cert)
 assert {frozenset(row['edges']) for row in families['families']}==expected
 for i in range(6):
  # Every cycle that uses i gives an upper bound; the minimum is attained.
  cap=min(best*len(c)-t+weights[i] for c,t in zip(circuits,totals) if i in c)
  budget=edge_budget(graph,cert,str(i));assert Fraction(budget['weight_limit'])==cap
  assert Fraction(budget['headroom'])==cap-weights[i]
  assert budget['max_safe_integer']==int(cap//1)
  assert budget['first_breaching_integer']==int(cap//1)+1
  verify_budget(graph,budget)
print('729 weight vectors: all critical-family edge groups match known simple cycles; 4374 edge limits, floors and strict breaches match independent formulas')

def run(args,src=None):
 env=os.environ.copy()
 env.pop('PYTHONINTMAXSTRDIGITS',None)
 return subprocess.run([sys.executable,*args],input=src,capture_output=True,text=True,env=env)
graph_file='examples/inspection-cell.json'
bd=run(['tempo.py','budget',graph_file,'stroke','--json']);assert bd.returncode==0
valid=run(['proof.py',graph_file,'-'],bd.stdout);assert valid.returncode==0;print(valid.stdout.strip())
for field,bad in [('weight_limit','11'),('return_path',['interlock','unload']),('distances',{'feed':6,'camera':5,'press':0,'release':0}),('first_breach_witness_mean','13/2')]:
 claim=json.loads(bd.stdout);claim[field]=bad
 check=run(['proof.py',graph_file,'-'],json.dumps(claim));print('tampered',field,check.returncode,check.stderr.strip());assert check.returncode==2
for weight,period in [(10,'13/2'),(11,'20/3')]:
 update=run(['tempo.py','compare',graph_file,'stroke',str(weight)])
 assert update.returncode==0 and ('Period      '+period+' time') in update.stdout.split('EDIT')[1]
 print('updated stroke',weight,'period',period)
if hasattr(sys,'set_int_max_str_digits'):sys.set_int_max_str_digits(10000)
m=int('9'*4299)
ring={'nodes':list(map(str,range(12))),'edges':[{'id':str(i),'from':str(i),'to':str((i+1)%12),'weight':m if i else m-1} for i in range(12)]}
with tempfile.TemporaryDirectory() as temp:
 path=Path(temp)/'ring.json';path.write_text(json.dumps(ring))
 for command in [['solve'],['budget','0']]:
  args=[command[0],str(path),*command[1:],'--json'];proc=run(['tempo.py',*args]);assert proc.returncode==0,proc.stderr
  obj=json.loads(proc.stdout);c=obj.get('baseline',obj)
  assert c['mean']=={'numerator':12*m-1,'denominator':12}
  accepted=run(['proof.py',str(path),'-'],proc.stdout);assert accepted.returncode==0,accepted.stderr
  print(command[0],'12-node huge ring input_digits',len(str(m)),'numerator_digits',len(str(12*m-1)),'denominator',12,'native export bytes',len(proc.stdout.encode()),'checker exit',accepted.returncode)
