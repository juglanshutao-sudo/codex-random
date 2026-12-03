"""Run from the project root. Argument is the verified Mozilla .eml attachment."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

def cli(*args):
    return subprocess.run([sys.executable,"flowed.py",*map(str,args)],capture_output=True,text=True)

def readledger(out):
    return json.loads((out/"ledger.json").read_text())

def meaning(r):
    return [(u["kind"],u["depth"],u["text"]) for u in r["units"]]

def eml(mode, body):
    return b"Content-Type: text/plain; charset=us-ascii; format=flowed; delsp=yes\r\nContent-Transfer-Encoding: "+mode+b"\r\n\r\n"+body

real=Path(sys.argv[1]).resolve()
print("Mozilla bytes,sha256",real.stat().st_size,hashlib.sha256(real.read_bytes()).hexdigest())
with tempfile.TemporaryDirectory() as name:
    work=Path(name)
    for w in (24,72):
        first, second = work/f"first{w}", work/f"second{w}"
        assert cli("proof",real,first,"--width",w).returncode==0
        assert cli("proof",first/"reflow.eml",second,"--width",w).returncode==0
        a,b=readledger(first),readledger(second)
        print("real width/source/units/line7-end/line7-payload/roundtrip",
              w,len(a["physical"]),len(a["units"]),a["units"][6]["last"],
              len(a["units"][6]["text"].encode()),meaning(a)==meaning(b))
    cases={
        "nested-quote-signature": (b"7bit",b">> a  \r\n>> b\r\n> >literal\r\n> -- \r\n"),
        "qp-literal-padding":(b"quoted-printable",b"A  \t \r\nB\r\n"),
        "qp-real-marker":(b"quoted-printable",b"A=20\r\nB\r\n"),
        "cte-comment":(b"base64 (archive)",b"QQ0K\r\n"),
        "quoted-width":(b"7bit",b">abcd \r\n>efg\r\n"),
    }
    for tag,(mode,body) in cases.items():
        src,out=work/(tag+".eml"),work/tag
        src.write_bytes(eml(mode,body))
        p=cli("proof",src,out,"--width",8)
        if p.returncode:
            print(tag,p.returncode,p.stderr.strip())
        else:
            r=readledger(out)
            print(tag,meaning(r),"warnings",r["warnings"],"display",repr((out/"proof.txt").read_text()))
    print("included multipart/parts",cli("parts","examples/handover.eml").stdout.splitlines())
    attached=work/"attached"
    assert cli("proof","examples/handover.eml",attached,"--part",2).returncode==0
    print("selected attachment",readledger(attached)["part"],readledger(attached)["format"])
