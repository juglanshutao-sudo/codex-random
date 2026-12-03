import copy
import itertools
import json
from pathlib import Path
import subprocess
import tempfile
def run(*args):
    return subprocess.run(["python","-B","dominion.py",*map(str,args)],capture_output=True,text=True)
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    game=root/"source.pg";edited=root/"edited.pg";cert=root/"stored.sol";report=root/"replay.json"
    for char in ("\u0085","\u2028","\u2029","😀","\n"):
        label="检查"+char+"重开"
        game.write_text("parity 0;\r\n0 0 0 0 "+json.dumps(label)+";\r\n")
        a=run("edit",game,"--priority",0,1);assert a.returncode==0
        edited.write_text(a.stdout)
        a=run("solve",edited);assert a.returncode==0;cert.write_text(a.stdout)
        assert json.loads(run("check",edited,cert).stdout)["valid"]
        a=run("play",edited,cert,"--start",0);report.write_text(a.stdout);g=json.loads(a.stdout)
        assert g["decisions"][0]["label"]==label and g["winner"]==1
        assert json.loads(run("audit-play",edited,cert,report).stdout)["valid"]
        print("saved Unicode label, certificate, play verified",hex(ord(char)))
    game=Path("examples/handshake.pg")
    cert.write_text(run("solve",game).stdout)
    for pairs,expected in [([],0),([(1,2),(2,1)],1),([(1,2),(2,4)],0)]:
        moves=[item for v,w in pairs for item in ("--move",v,w)]
        a=run("play",game,cert,"--start",0,*moves);assert a.returncode==0
        report.write_text(a.stdout);g=json.loads(a.stdout)
        priorities={0:0,1:0,2:1,3:4,4:2,5:3,6:1}
        assert g["prefix"][-1]==g["cycle"][0]==g["cycle"][-1]
        assert max(priorities[v] for v in g["cycle"])%2==expected==g["winner"]
        assert g["certified_winner"]==0
        assert json.loads(run("audit-play",game,cert,report).stdout)["valid"]
        print("walk",pairs,"prefix",g["prefix"],"cycle",g["cycle"],"actual",expected,"certificate",g["certified_winner"])
    for key,value in (("winner",1),("cycle",[1,2,1]),("max_priority",99),("decisions",[])):
        bad=copy.deepcopy(g);bad[key]=value;report.write_text(json.dumps(bad))
        r=run("audit-play",game,cert,report)
        assert r.returncode==1,(key,r)
        print("tampered",key,r.returncode,r.stdout.strip())
