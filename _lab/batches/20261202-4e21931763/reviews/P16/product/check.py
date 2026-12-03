"""Invoke the public prover, concrete evaluator and certificate reader in an isolated folder."""
import json, subprocess, sys, tempfile
from pathlib import Path
root=Path(sys.argv[1]).resolve()
def cmd(tool,*args):
    p=subprocess.run([sys.executable,'-B',str(root/tool),*map(str,args)],capture_output=True,text=True)
    return p.returncode,p.stdout,p.stderr
with tempfile.TemporaryDirectory() as tmp:
    folder=Path(tmp); source=folder/'case.json'; output=folder/'proof'
    def check(positive):
        source.write_text(json.dumps({'functions':{'f':{'params':['n'],'body':{'if0':'n','zero':{'return':0},'positive':{'call':'f','args':[positive]}}}}}))
        code,_,_=cmd('seal.py','check',source,'--save',output)
        cert=json.loads(output.read_text()); assert cmd('replay.py',source,output)[0]==0
        print('update',positive,'verdict',cert['status'],'exit',code)
        return cert
    strict=check({'pred':'n'}); assert strict['status']=='proved'
    weak=check('n'); assert weak['status']=='unproved'
    x=cmd('seal.py','run',source,'f',9,'--fuel',3)
    assert x[0]==3
    constant=check(0)
    for n in (0,1,2,17,99999):
        result=cmd('seal.py','run',source,'f',n,'--fuel',1)
        assert result[0]==0
    print('reset-to-zero: 0,1,2,17,99999 all return with fuel <= 1; direct proof follows by exhausting zero/positive branches')
    broken=dict(constant); broken['nodes']=[];output.write_text(json.dumps(broken))
    assert cmd('replay.py',source,output)[0]==2
    result=cmd('seal.py','check',root/'examples/relay.json','--budget',1,'--save',output)
    assert result[0]==3 and json.loads(output.read_text())['status']=='budget'
    assert cmd('replay.py',root/'examples/relay.json',output)[0]==2
    print('Incomplete closure, altered certificate and bounded budget correctly distinct.')
