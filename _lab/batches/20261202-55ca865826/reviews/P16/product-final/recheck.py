"""Run from the frozen Delta Folio root."""
from pathlib import Path
from subprocess import run
import sys, json, tempfile, copy
sys.path.insert(0,str(Path.cwd()))
from engine import Stream
from rules import Program
def cli(tool,*args,data=None,rc=0):
    r=run([sys.executable,tool,*map(str,args)],input=data,capture_output=True,text=True)
    assert r.returncode==rc,(rc,r.returncode,r.stderr,r.stdout)
    return r
out={}
s=Stream(Program('input dep/2\noutput reach\nreach(A,B) :- dep(A,B).'),check=True,proofs=True)
a=('reach',('app','core')); b=('reach',('a','b'))
s.update(0,'dep',list(a[1]),1); rec=s.advance(1)[0]; rec['added'].pop();rec['removed'].append(b)
s.update(1,'dep',list(a[1]),-1);s.update(1,'dep',list(b[1]),1);rec=s.advance(2)[0];rec['removed'].clear();rec['added'].append(a)
assert s.snapshot(0)==[a] and s.snapshot(1)==[b] and s.explain(0,*a)['present'] and not s.explain(1,*a)['present']
out['mutated_returned_deltas']={'time0':s.snapshot(0),'time1':s.snapshot(1)}
for k,(first,last) in {'signed_count':('-1','1'),'time':('0','1'),'frontier':('1','2')}.items():
    line='{"'+k+'":'+first+',"'+k+'":'+last+'}' if k=='frontier' else '{"relation":"dep","row":["a","b"],'+('"time":0,' if k=='signed_count' else '"signed_count":1,')+'"'+k+'":'+first+',"'+k+'":'+last+'}'
    r=cli('folio.py','demo/dependency.dl','-',data='\n'+line+'\n',rc=2)
    assert 'line 2' in r.stderr;out['duplicate_'+k]=r.stderr.strip()
with tempfile.TemporaryDirectory() as root:
    root=Path(root)
    queries=sum((['--explain',t,'depends','["app","core"]'] for t in [0,2,3]),[])
    args=['demo/dependency.dl','demo/stream.jsonl','--verify',*queries]
    exported=cli('folio.py',*args).stdout;assert cli('folio.py',*args).stdout==exported
    rows=[json.loads(row) for row in exported.splitlines()];certs=[r['explanation'] for r in rows if 'explanation' in r]
    export=root/'proofs.jsonl';export.write_text(exported)
    valid=json.loads(cli('check_proofs.py',*args[:2],export).stdout);assert valid['nodes']==8
    leaves=lambda c:[n['fact'][1] for n in c['nodes'] if n['rule']==0]
    assert leaves(certs[0])==[['app','left'],['left','core']] and leaves(certs[1])==[['app','right'],['right','core']] and not certs[2]['nodes']
    out['replacement_proofs']={'checks':valid,'leaves':list(map(leaves,certs))}
    bad=copy.deepcopy(certs[1]);bad['nodes'][0]['fact'][1]=['app','left'];export.write_text(json.dumps({'explanation':bad}));out['stale_leaf']=cli('check_proofs.py',*args[:2],export,rc=2).stderr.strip()
    bad=copy.deepcopy(certs[2]);bad['as_of']=2;export.write_text(json.dumps({'explanation':bad}));out['wrong_time_absence']=cli('check_proofs.py',*args[:2],export,rc=2).stderr.strip()
print(json.dumps(out,indent=2))
