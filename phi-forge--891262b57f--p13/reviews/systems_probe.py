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
if (d/'lowering.py').exists():
    def cmd(name,*args):
        r=run(name,*args)
        assert r.returncode==0,(name,r.stderr)
        return json.loads(r.stdout)
    def bb(phi,code,term):
        return {'phi':phi,'code':code,'term':term}
    exit_label='edge_head_to_head'
    rotation={'a.1':{'entry':'a.0','head':'b.1'},
              'b.1':{'entry':'b.0','head':'c.1'},
              'c.1':{'entry':'c.0','head':'a.1'},
              'f.1':{'entry':0,'head':'a.1'},
              'i.1':{'entry':'n.0','head':'i.2'}}
    irr={'kind':'ssa','entry':'entry','params':['a.0','b.0','c.0','n.0'],'blocks':{
        'entry':bb({},[],['jmp','head']),
        'head':bb(rotation,[['i.2','sub','i.1',1]],['br','i.1','head',exit_label]),
        exit_label:bb({},[['z.0','mul','a.1',1000],['z.1','mul','b.1',100],['z.2','mul','c.1',10],['z.3','add','z.0','z.1'],['z.4','add','z.3','z.2'],['z.5','add','z.4','f.1']],['ret','z.5'])}}
    sp=out/'rotation.ssa.json';sp.write_text(json.dumps(irr))
    m=cmd('lower',sp); mp=out/'rotation.mutable.json';mp.write_text(json.dumps(m))
    plan=cmd('lower-plan',sp)
    split=[step for step in plan if step['placement']=='split_edge'];assert len(split)==1
    edge=split[0]['block'];assert edge not in irr['blocks']
    assert m['blocks']['head']['term'][2:]==[edge,exit_label] and m['blocks'][edge]['term']==['jmp','head']
    assert all(set(b)=={'code','term'} for b in m['blocks'].values())
    for i in range(7):
        a,b,c,f=2,5,7,0
        for _ in range(i):a,b,c,f=b,c,a,a
        want=1000*a+100*b+10*c+f
        actual=cmd('lower-check',sp,2,5,7,i,'--trace')
        assert actual['ssa_return']==actual['mutable_return']==want
        expected_path=['entry','head']+[e for _ in range(i) for e in (edge,'head')]+[exit_label]
        assert actual['lowered_path']==expected_path
        assert cmd('compare',mp,2,5,7,i)['source_return']==want
    print('V3 3-cycle + fan-out on critical backedge; split',edge,'moves',len(split[0]['scheduled']),'7/7 numeric and full path checks')
    print('V2 SCC:',cmd('cycles',src))
