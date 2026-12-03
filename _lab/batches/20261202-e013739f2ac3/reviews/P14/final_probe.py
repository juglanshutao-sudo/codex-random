"""Independent example. An earlier overwrite changes the value of an outgoing set."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

model={"horizon":7,"initial":{"p":3,"q":7},"rules":{"overwrite":{"op":"set"},
       "increment":{"op":"add","send":{"to":"q","kind":"overwrite","delay":2,"value":"state"}}},
       "roots":[{"id":"z","t":4,"to":"p","kind":"increment","value":1},
                {"id":"a","t":1,"to":"p","kind":"overwrite","value":10}]}
with TemporaryDirectory() as folder:
    f=Path(folder)/"m.json"
    s=Path(folder)/"s.json"
    f.write_text(json.dumps(model))
    for stage,extra in [("wire",[]),("ready",[["deliver","+z/0"]]),
                        ("history",[["deliver","+z/0"],["run","q"]])]:
        schedule=[["deliver","+z"],["run","p"],*extra,["deliver","+a"],["run","p"]]
        s.write_text(json.dumps(schedule))
        for mode in ("messages","direct"):
            r=subprocess.run([sys.executable,"-B","simulate.py",str(f),"--schedule",str(s),
                              "--cancellation",mode,"--json"],capture_output=True,text=True,check=True)
            out=json.loads(r.stdout); actual=out["optimistic"]
            rows=[(v["id"],v["value"],v["before"],v["after"]) for v in actual["events"]]
            assert rows==[("a",10,3,10),("z",1,10,11),("z/0",11,7,11)]
            assert out["match"] and actual["state"]=={"p":11,"q":11}
            log=out["trace"]
            counts=[sum(v["action"]==k for v in log) for k in ["deliver+","deliver-","direct-cancel"]]
            expect_direct=mode=="direct" and stage!="history"
            assert bool(counts[2])==expect_direct and counts[1]==int(not expect_direct)
            print(stage,mode,"delivered +/- and direct",counts,"state",actual["state"])
