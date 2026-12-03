"""Execute from the V3 project root."""
import json, tempfile, subprocess
from pathlib import Path

def run(*args, rc=0):
    p=subprocess.run(["python3","-B","forge.py",*args],capture_output=True,text=True)
    assert p.returncode==rc,(args,p)
    return p.stdout.strip() or p.stderr.strip()

with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp); case=d/"input.json";mid=d/"mid.json";ready=d/"ready.json";bad=d/"bad.json";full=d/"full.json";u=d/"unbound.json"
    u.write_text("null")
    for filename in ("chain","containment"):
        original=json.loads(Path("examples",filename+".json").read_text());configured=json.loads(json.dumps(original))
        run("run","examples/"+filename+".json","-o",full)
        for k in (0,2,5,9):
            configured["limits"]["steps"]=k;case.write_text(json.dumps(configured));run("run",case,"-o",mid)
            obj=json.loads(mid.read_text())
            if obj["status"]=="closed":continue
            assert obj["reason"]=="steps"
            run("verify",mid,"--against",case)
            for mode in ("verify","explain"):
                print(mode,filename,k,run(mode,mid,"--against",u,rc=2))
            sentinel=b"retain";ready.write_bytes(sentinel)
            run("resume",mid,"--against",u,"--steps","2000","-o",ready,rc=2)
            assert ready.read_bytes()==sentinel
            active=obj["rounds"][-1]["visits"][-1];active["ends"][0]+="a"
            bad.write_text(json.dumps(obj));run("resume",bad,"--steps","2000","-o",ready,rc=2)
            assert ready.read_bytes()==sentinel
            run("resume",mid,"--against",case,"--steps","2000","-o",ready)
            assert ready.read_bytes()==full.read_bytes()
            print(filename,"step budget",k,"old counters",obj["used"],"byte-identical final",len(ready.read_bytes()))
    original=json.loads(Path("examples/chain.json").read_text());original["limits"]["peaks"]=0;original["limits"]["steps"]=0
    case.write_text(json.dumps(original));run("run",case,"-o",mid)
    assert json.loads(mid.read_text())["reason"]=="peaks"
    run("resume",mid,"--peaks","500","-o",ready);assert json.loads(ready.read_text())["reason"]=="steps"
    run("resume",ready,"--steps","2000","-o",mid);run("run","examples/chain.json","-o",full)
    assert full.read_bytes()==mid.read_bytes()
    print("two interruption types in sequence: peaks → steps → closed; exact original 24-peak report")
