"""Fresh CLI fixture in a temporary directory. Run with spool.py in cwd."""
from email import policy
from email.parser import BytesParser
from pathlib import Path
import base64
import hashlib
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

def call(*args,status=0):
    r=subprocess.run([sys.executable,"spool.py",*map(str,args)],capture_output=True)
    print(r.stdout.decode().strip() or r.stderr.decode().strip())
    assert r.returncode==status
def digest(b):
    return hashlib.sha256(b).hexdigest()

with TemporaryDirectory() as tmp:
    t=Path(tmp); src=t/"custom.mbox"; target=t/"unpacked"
    env=[b"From synthetic0 Tuesday\r\n",b"From synthetic1 Monday\n",b"From synthetic2 Friday\r\n",b"From synthetic3"]
    headers=b"From: tester@example.invalid\r\nSubject: Example\nContent-Type: application/octet-stream\r\nContent-Transfer-Encoding: base64\r\n\r\n"
    binary=b"\x00\xff\r\nopaque"+bytes(range(16))
    core=[headers+base64.b64encode(binary)+b"\r\n",b"",b"Subject: Notes\n\nFrom plain\r\n>From twice\n"+b">"*513+b"From nested\r\nraw\rFrom inside\x00\xfe\n",b""]
    wire=[core[0],b"",b"Subject: Notes\n\n>From plain\r\n>>From twice\n"+b">"*514+b"From nested\r\nraw\rFrom inside\x00\xfe\n",b""]
    raw=b"".join(e+m for e,m in zip(env,wire));src.write_bytes(raw)
    call("split",src,target);call("inspect",target);call("verify",target,"--against",src)
    obj=json.loads((target/"manifest.json").read_text()); pos=0
    for i,(e,m,b,row) in enumerate(zip(env,wire,core,obj["messages"]),1):
        assert pos==row["offset"] and raw[pos:pos+len(e)+len(m)]==e+m
        assert base64.b64decode(row["envelope_b64"])==e
        assert (target/f"{i:06}.eml").read_bytes()==b and row["eml"]["sha256"]==digest(b)
        pos+=len(e)+len(m)
    assert pos==len(raw)
    parsed=BytesParser(policy=policy.default).parsebytes((target/"000001.eml").read_bytes())
    assert parsed.get_payload(decode=True)==binary
    out=t/"restored.mbox";call("pack",target,out);assert out.read_bytes()==raw
    changed=target/"000003.eml";changed.write_bytes(changed.read_bytes()+b"X")
    call("pack",target,t/"failed.mbox",status=1);assert not (t/"failed.mbox").exists()
    recovered=t/"recovery";call("split",src,recovered);call("pack",recovered,t/"final.mbox")
    assert (t/"final.mbox").read_bytes()==raw
    print(f"4 records; {len(raw)} bytes; decoded attachment {len(binary)} bytes; original/recovered SHA256 {digest(raw)}")
