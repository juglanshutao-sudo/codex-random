"""Independent partial and complete certificate requery workflows, /root/systems_panel."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile

root=Path(__file__).resolve().parents[1]


def invoke(tool,*args):
    result=subprocess.run([sys.executable,"-B",str(root/tool),*map(str,args)],capture_output=True)
    return result.returncode,result.stdout,result.stderr.decode().strip()


with tempfile.TemporaryDirectory() as dd:
    d=Path(dd)
    m,old,new,q=(d/n for n in ["src.json","prior.json","new.json","goals.json"])
    net={"places":["kit","paper","seal"],"initial":[2,0,0],
         "transitions":[{"name":"split","pre":[2,0,0],"post":[0,1,1]}],"targets":[[0,1,0]]}
    m.write_text(json.dumps(net))
    q.write_text(json.dumps([[0,0,1],[1,1,0],[1,0,0],[0,0,1]]))
    for budget,missing in [(1,"unknown"),(2,"uncoverable")]:
        rc,stdout,err=invoke("omega.py",m,"--nodes",budget,"--witness-states",2,"--export",old)
        assert rc==0,err
        old_doc=json.loads(old.read_text())
        rc,stdout,err=invoke("omega.py",m,"--reuse",old,"--targets",q,"--witness-states",0,"--export",new)
        assert rc==0,err
        doc=json.loads(new.read_text())
        statuses=[item["status"] for item in doc["queries"]]
        print("requery",budget,statuses,"node table identical",doc["nodes"]==old_doc["nodes"],"positive witness",doc["queries"][0]["witness"])
        assert old_doc["nodes"]==doc["nodes"] and statuses==["covered",missing,"covered","covered"]
        rc,stdout,err=invoke("check.py",m,new,"--targets",q)
        print("new certificate",rc,json.loads(stdout))
        assert rc==0
        old_bytes=old.read_bytes()
        invalid=invoke("omega.py",m,"--reuse",old,"--targets",q,"--export",old)
        print("attempt to overwrite seed",invalid[0],old.read_bytes()==old_bytes)
        assert invalid[0]==2 and old.read_bytes()==old_bytes
    # Check a changed saved certificate before any valid-looking new result is published.
    doc=json.loads(old.read_text())
    doc["nodes"][1]["raw"]=[2,0,0]
    old.write_text(json.dumps(doc))
    before=new.read_bytes()
    rc,_,err=invoke("omega.py",m,"--reuse",old,"--targets",q,"--export",new)
    print("bad source proof",rc,"previous export preserved",new.read_bytes()==before,err)
    assert rc==2 and new.read_bytes()==before
