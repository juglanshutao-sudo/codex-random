import json,sys,subprocess,pathlib
import tempfile
d=pathlib.Path.cwd()
tmp=tempfile.TemporaryDirectory()
out=pathlib.Path(tmp.name)
def block(code,term):return {'code':code,'term':term}
prog={'kind':'mutable','entry':'entry','params':['gate','n'],'blocks':{
 'entry':block([['v','mov',1]],['br','gate','A','B']),
 'A':block([['v','add','v',2],['n','sub','n',1],['again','lt',0,'n']],['br','again','B','done']),
 'B':block([['v','mul','v',3],['n','sub','n',1],['again','lt',0,'n']],['br','again','A','done']),
 'done':block([],['ret','v'])}}
def run(cmd,*args):return subprocess.run([sys.executable,'-B',str(d/'forge.py'),cmd,*map(str,args)],capture_output=True,text=True)
src=out/'two-headers.json';src.write_text(json.dumps(prog))
ssa=out/'two-headers.ssa.json'; p=run('compile',src);assert not p.returncode,p.stderr;ssa.write_text(p.stdout)
print('verify',json.loads(run('verify',ssa).stdout))
dom={k:v['dominators'] for k,v in json.loads(run('analyze',src).stdout).items()};assert dom=={'entry':['entry'],'A':['A','entry'],'B':['B','entry'],'done':['done','entry']},dom
for gate in (0,1):
 for n in range(-2,16):
  count=max(1,n); path=['entry'];v=1;at='A' if gate else 'B'
  for _ in range(count):
   path.append(at);v=v+2 if at=='A' else v*3;at='B' if at=='A' else 'A'
  path.append('done')
  got=json.loads(run('run-ssa',ssa,gate,n,'--trace').stdout)
  assert (got['ssa_return'],got['path'])==(v,path)
print('independent arithmetic+path on irreducible two-header SCC: 36/36')
bad=json.loads(ssa.read_text());dest=next(iter(bad['blocks']['done']['phi'])); bad['blocks']['done']['phi'][dest]['B']=bad['blocks']['A']['code'][0][0];bp=out/'bad.ssa.json';bp.write_text(json.dumps(bad))
for cmd,args in [('verify',[bp]),('run-ssa',[ssa,1,10,'--fuel',2])]:
 r=run(cmd,*args);print(cmd,r.returncode,r.stderr.strip());assert r.returncode==2
