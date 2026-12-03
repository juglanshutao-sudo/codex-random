"""Run from this project against its V1 checkout; logs only, no source changes."""
import json
from pathlib import Path
import subprocess
import tempfile


def run(*args, code=0, structured=True):
    cmd = ["python3", "stage.py", *map(str, args)]
    if structured:
        cmd += ["--json"]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    assert proc.returncode == code, (cmd, proc.returncode, proc.stderr)
    print("$", " ".join(cmd), "=>", proc.returncode)
    return json.loads(proc.stdout) if structured else proc.stdout + proc.stderr


def counts(rehearsal):
    return [len(rehearsal["initial"]["worlds"])] + [
        len(r["after"]["worlds"]) for r in rehearsal["rounds"] if "after" in r]


night = Path("examples/night-watch.json")
full, omitted = run("run",night), run("run",night,"--omit","bell")
assert counts(full) == [8,7,4,1] and counts(omitted) == [8,8,8,8]
print("world counts",counts(full),counts(omitted))
minimal = run("shortest",night)
script = json.loads(night.read_text())
remove = [a for r in script["rounds"] for line in r["lines"] if line["id"] not in minimal["lines"]
          for a in ("--omit",line["id"])]
replayed = run("run",night,*remove)
assert replayed["rounds"][-1]["after"]["worlds"] == minimal["worlds"]
assert replayed["first_reveal"]==3
print("minimum", minimal["lines"], minimal["worlds"])
assert run("shortest",night,"--budget",1)["status"]=="budget"
print(run("run",night,"--omit","missing",code=2,structured=False).strip())
same = run("run","examples/curtain-together.json")
apart = run("run","examples/curtain-apart.json",code=1)
assert counts(same)==[2,1] and apart["rounds"][-1]["rejected"] == ["reply"]
print("dishonest JSON evidence",json.dumps(apart["rounds"][-1]["lines"][0]["evidence"],ensure_ascii=False))
print("dishonest human transcript excerpt")
print(run("run","examples/curtain-apart.json",code=1,structured=False).split("第 2 轮")[1].strip())
print("honest cue exported keys",sorted(same["rounds"][0]["lines"][0]))
with tempfile.TemporaryDirectory() as tmp:
    custom = json.loads(Path("examples/curtain-together.json").read_text())
    custom["goal"]=["not",["K","听众","亮"]]
    path=Path(tmp)/"goal-at-opening.json"
    path.write_text(json.dumps(custom))
    out=run("run",path)
    assert out["first_reveal"] == 0 and not out["rounds"][-1]["after"]["goal"]["value"]
    assert run("shortest",path)["lines"] == []
    print("custom goal initially true, subsequently false, zero-length shortest")
