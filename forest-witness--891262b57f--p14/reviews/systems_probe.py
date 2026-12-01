import json,sys,subprocess,pathlib,math
import tempfile
d=pathlib.Path.cwd()
tmp=tempfile.TemporaryDirectory()
home=pathlib.Path(tmp.name)
ref=lambda n:{'ref':n}
rules=[['S',[ref('S'),ref('S'),ref('S')]],['S',[ref('U')]],['S',[ref('V')]],['U',['x']],['V',['x']]]
g=home/'ternary.json';g.write_text(json.dumps({'start':'S','rules':rules}))
def run(*args):return subprocess.run([sys.executable,'-B',str(d/'witness.py'),str(g),*args],capture_output=True,text=True)
def check(rows,i=0):
 row=rows[i];a,b=row['span']
 if 'token' in row:assert row['token']=='x' and b==a+1;return row['token'],a,b
 lhs,rhs=rules[row['rule']];assert lhs==row['symbol'] and len(rhs)==len(row['children']); offset=a
 for child,sym in zip(row['children'],rhs):
  actual,start,end=check(rows,child);assert actual==(sym if isinstance(sym,str) else sym['ref']) and start==offset;offset=end
 assert offset==b;return lhs,a,b
for n in range(19):
 r=run('--forest',*(['x']*n));j=json.loads(r.stdout)
 k=(n-1)//2
 want=0 if not n%2 else math.comb(3*k,k)//(2*k+1)*(2**n)
 assert j['parse_count']==want and r.returncode==int(want==0),(n,j['parse_count'],want)
 for w in j['witnesses']:assert check(w)==('S',0,n)
 if want>1:assert j['witnesses'][0]!=j['witnesses'][1]
 if n==17:print(n,want,j['forest_nodes'],j['packed_families'])
print('19/19 counts & status matched ternary Fuss-Catalan with two leaf derivations; all witnesses valid')
r=run('--json','x','q');print(r.returncode,json.loads(r.stdout)['failure'])
r=run('--json',*(['x']*129));print(r.returncode,r.stderr.strip());assert r.returncode==2
