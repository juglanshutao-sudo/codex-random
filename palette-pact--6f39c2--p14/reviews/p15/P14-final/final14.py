import json, subprocess, sys
from pathlib import Path
src=Path(sys.argv[1])
root=Path(__file__).resolve().parent
def audit(name, expected, obj, *args):
    fixture=root/"independent-result.json"
    fixture.write_text(json.dumps(obj))
    p=subprocess.run([sys.executable,"-B",str(src/"verify.py"),str(src/"examples"/(name+".json")),str(fixture),*args],capture_output=True,text=True)
    assert p.returncode==expected, (p.returncode,p.stderr)
    print(name, "rc",p.returncode,(p.stdout or p.stderr).strip())
def obj(name):
    return json.loads((src/"examples"/(name+".result.json")).read_text())
a=obj("counter")
audit("counter",0,a)
audit("counter",3,a,"--limit","1")
a["edges"][0]["after"]="21"
audit("counter",2,a)
b=obj("odd-cycle")
audit("odd-cycle",0,b)
first=next(iter(b["deletion_witnesses"]))
b["deletion_witnesses"][first]={n:"#000000" for n in b["deletion_witnesses"][first]}
audit("odd-cycle",2,b)
