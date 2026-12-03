"""Full-index recovery from a manifest-only copy with quote levels and an empty record."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
def call(*args,code=0):
    p=subprocess.run([sys.executable,"spool.py",*map(str,args)],capture_output=True,text=True)
    assert p.returncode==code,(p.stderr,p.returncode,code)
    return p.stdout.strip() or p.stderr.strip()
with TemporaryDirectory() as t:
    root=Path(t);src=root/'s.mbox';bundle=root/'bundle'
    env=[b'From A\r\n',b'From B\n',b'From C\n']
    wire=[b'\n>x\n>>>From old\r\n',b'',b'Tail\xff']
    expected=[b'\n>x\n>>From old\r\n',b'',b'Tail\xff']
    raw=b''.join(a+b for a,b in zip(env,wire));src.write_bytes(raw);call('split',src,bundle)
    for p in bundle.glob('*.eml'):p.unlink()
    rep=json.loads(call('audit',bundle,'--against',src,'--json',code=1))
    assert rep['verified_messages']==0 and len(rep['issues'])==3
    off=0
    for j,(e,b,eml) in enumerate(zip(env,wire,expected)):
        for pos in [off,off+len(e)+len(b)-1]:
            out=root/f'{pos}.eml'
            call('recover',bundle,src,out,'--offset',pos,'--source-sha256',hashlib.sha256(raw).hexdigest())
            assert out.read_bytes()==eml
            print('offset',pos,'message',j+1,'eml_len',len(eml))
        off+=len(e)+len(b)
    wrong=root/'foreign.mbox';wrong.write_bytes(raw[:-1]+b'Z')
    no=root/'bad.eml'
    print(call('recover',bundle,wrong,no,'--message',1,code=1));assert not no.exists()
