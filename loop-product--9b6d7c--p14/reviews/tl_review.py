import itertools,json,random,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
root=Path(tempfile.mkdtemp())
def run(*args,status=0):
 p=subprocess.run([sys.executable,'-B','loop.py',*args],text=True,capture_output=True)
 assert p.returncode==status,(p.returncode,p.stderr)
 return p.stdout
def color_matrix(n,pairs):
 colors=list(itertools.product((0,1),repeat=n))
 def at(label,top,bottom):return (top if label[0]=='T' else bottom)[int(label[1:])-1]
 return np.array([[int(all(at(a,t,b)==at(c,t,b) for a,c in pairs)) for b in colors] for t in colors],dtype='int64')
def generator_pairs(n,i):
 return [[f'T{i}',f'T{i+1}'],[f'B{i}',f'B{i+1}']]+[[f'T{j}',f'B{j}'] for j in range(1,n+1) if j not in (i,i+1)]
rng=random.Random(94014)
for n in (2,3,4,5):
 mats={i:color_matrix(n,generator_pairs(n,i)) for i in range(1,n)}
 for length in (0,1,2,5,13,17):
  word=[rng.choice(list(mats)) for _ in range(length)]
  raw=run('--n',str(n),'--left',' '.join('e'+str(i) for i in word),'--json')
  path=root/'cert.json';path.write_text(raw); cert=json.loads(path.read_text())['left']
  want=np.eye(2**n,dtype='int64')
  for i in word:want=want@mats[i]
  actual=color_matrix(n,cert['pairs'])*2**cert['exponent']
  assert np.array_equal(want,actual),(n,word)
print('24 independent two-color transfer matrix checks matched; widths 2–5, lengths 0–17, seed 94014')
for fixture,expected in [('two-loops',2),('long-loop',1)]:
 cert=json.loads(run('--input',f'examples/{fixture}.json','--json'))['left']
 assert cert['exponent']==expected
 print(fixture,cert['exponent'],[w['edges'] for w in cert['steps'][-1]['walks'] if w['kind']=='loop'])
assert run('--input','examples/crossing.json',status=2)==''
assert run('--n','1','--left','e1',status=2)==''
print('crossing and impossible width-one generator rejected')
