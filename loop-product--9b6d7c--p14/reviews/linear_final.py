import random,subprocess,sys,json,tempfile,copy
from pathlib import Path
from sympy import Poly,Symbol
d=Symbol('d');rng=random.Random(143);tmp=Path(tempfile.mkdtemp())
def call(tool,*args,rc=0):
 p=subprocess.run([sys.executable,'-B',tool,*map(str,args)],capture_output=True,text=True)
 assert p.returncode==rc,(p.returncode,p.stderr)
 return (p.stdout if rc==0 else p.stderr).strip()
def write(file,obj):
 path=tmp/file;path.write_text(json.dumps(obj));return path
def terms(poly):
 return {str(k[0]):int(c) for k,c in Poly(poly,d).terms() if c}
def random_poly():return sum(rng.randint(-3,3)*d**k for k in (0,1,2))
for ncase in range(14):
 a,b=1,0;factors=[]
 for i in range(1+ncase%4):
  x,y=random_poly(),random_poly()
  factors.append([dict(coefficient=terms(x),word=[]),dict(coefficient=terms(y),word=['e1'])])
  a,b=a*x,a*y+b*x+d*b*y
 path=write('sum.json',dict(n=2,factors=factors))
 out=json.loads(call('linear.py',path,'--json'))
 actual={tuple(map(tuple,row['pairs'])):row['coefficient'] for row in out['result']}
 pairsI=(('T1','B1'),('T2','B2'));pairsE=(('T1','T2'),('B1','B2'))
 assert actual=={k:v for k,v in [(pairsI,terms(a)),(pairsE,terms(b))] if v}
print('14 formal polynomial products: all coefficients (including zeros) matched TL2 recurrence')
src=write('word.json',dict(n=3,left=['e1','e1','e2','e1']))
cert=json.loads(call('loop.py','--input',src,'--json'))
path=write('cert.json',cert);print(call('check_certificate.py',path,'--input',src))
c2=copy.deepcopy(cert)
for step in c2['left']['steps']:
 step['walks'].reverse()
 for w in step['walks']:w['edges'].reverse();w['vertices'].reverse()
assert '相符' in call('check_certificate.py',write('reverse.json',c2),'--input',src)
c2['left']['steps'][1]['walks']=[w for w in c2['left']['steps'][1]['walks'] if w['kind']!='loop']
assert '漏走' in call('check_certificate.py',write('removed.json',c2),'--input',src,rc=2)
wrong=write('wrong.json',dict(n=3,left=['e1','e2','e1','e1']))
wr=json.loads(call('loop.py','--input',wrong,'--json'))
assert wr['left']['pairs']==cert['left']['pairs'] and wr['left']['exponent']==cert['left']['exponent']
assert '原题不符' in call('check_certificate.py',path,'--input',wrong,rc=2)
print('all-path reversal preserved; missing loop rejected; same-result alien source rejected')
