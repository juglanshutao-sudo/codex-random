from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
workspace = TemporaryDirectory()
p = Path(workspace.name)
project = Path(__file__).resolve().parents[1]
def run(script, *args):
    return subprocess.run([sys.executable, "-B", str(project/script), *map(str,args)], capture_output=True)
def event(t,k,v):
    return {"op":"event","time":t,"key":k,"value":v}
def wm(t):
    return {"op":"watermark","time":t}
def save(path,rows):
    path.write_text("".join(json.dumps(row)+"\n" for row in rows))
rows = [event(-1,"z",-2),event(-3,"a",4),wm(0),wm(0),event(-1,"a",-6),event(0,"a",9),wm(3),event(-2,"new",8),wm(100)]
log=p/"new.jsonl"
save(log, rows)
args=(log,"--width","5","--grace","3")
whole=run("works.py",*args)
def compact(rec):
    return (rec["at"], rec["kind"], rec["key"],rec.get("revision"),rec.get("total"),rec.get("value"))
parsed = list(map(json.loads,whole.stdout.splitlines()))
expected=[(3,"pane","a",1,4,None),(3,"pane","z",1,-2,None),(5,"pane","a",2,-2,None),(8,"late","new",None,None,8),(9,"pane","a",1,9,None)]
assert [compact(r) for r in parsed] == expected
assert run("oracle.py",*args).stdout == whole.stdout
for i in range(len(rows)+1):
    part=run("works.py",*args,"--through",i,"--save",p/"state")
    rest=run("works.py",log,"--resume",p/"state")
    assert part.returncode == rest.returncode == 0
    assert part.stdout+rest.stdout == whole.stdout
print("negative/closed-open, repeated mark, equality at E+grace, two keys ordered, negative adjustment, leap: passed")
print("10 checkpoint boundaries matched manual expectations")
valid=[event(0,"x",3),wm(10)]
save(log,valid)
zero=run("works.py",log,"--grace","0")
assert compact(json.loads(zero.stdout)) == (2,"pane","x",1,3,None)
save(log,valid+[event(1,"x",3)])
zero=run("works.py",log,"--grace","0")
assert [r["kind"] for r in map(json.loads,zero.stdout.splitlines())] == ["pane","late"]
print("grace 0 edge: passed")
run("works.py",log,"--through","0","--save",p/"state")
orig=(p/"state").read_bytes()
save(log,valid+[{"op":"watermark","time":9}])
bad=run("works.py",log,"--resume",p/"state","--save",p/"state")
assert bad.returncode==2 and (p/"state").read_bytes()==orig
save(log,valid+[wm(11)])
retry=run("works.py",log,"--resume",p/"state","--save",p/"state")
print("failure after first pane: old snapshot preserved; failed stdout rows",len(bad.stdout.splitlines()),"retry repeats first pane:",bad.stdout==retry.stdout)
bad_input=[event(0,"x",True),wm(10)]
save(log,bad_input)
engine=run("works.py",log); oracle=run("oracle.py",log)
print("invalid bool event: engine status",engine.returncode,"oracle status",oracle.returncode,"oracle stdout",oracle.stdout.decode().strip())
orig=log.read_bytes()
alias=run("works.py",log,"--save",log)
assert alias.returncode==2 and orig==log.read_bytes()
print("snapshot/journal alias protected")
