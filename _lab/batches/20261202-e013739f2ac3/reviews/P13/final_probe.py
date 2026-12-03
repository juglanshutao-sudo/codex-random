"""Independent public CLI check on recursive protocols with and without feedback."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

def run(script, *args, stdin=None):
    return subprocess.run([sys.executable, "-B", script, *map(str,args)], text=True,
                          input=stdin, capture_output=True)

with TemporaryDirectory() as d:
    protocol = Path(d)/"p.chor"
    ring = "roles P Q\nstart s\ns: P -> Q { again: s, done: end }\n"
    lock = "roles P Q\nstart s\ns: P -> Q { work: a }\na: Q -> P { receipt: s }\n"
    for source,depth,cap,budget,code,status in [
        (ring,3,3,100,0,"found"),(lock,2,4,100,1,"unreachable_within_capacity"),
        (ring,2,2,1,3,"budget_exhausted"),(ring,0,2,1,0,"found")]:
        protocol.write_text(source)
        args=[protocol,"P","Q",depth,"--capacity",cap,"--max-configs",budget]
        r=run("witness.py",*args)
        answer=json.loads(r.stdout)
        assert (r.returncode,answer["status"])==(code,status)
        if status=="found":
            witness=run("witness.py",*args,"--format","trace")
            snap=run("chorus.py","replay",protocol,"-","--prefix",stdin=witness.stdout)
            q=json.loads(snap.stdout)["queues"].get("P->Q",[])
            assert (snap.returncode,len(q),answer["length"])==(0,depth,depth)
        print(status, "depth",depth,"capacity",cap,"exit",r.returncode,
              "configurations",answer["discovered"],"length",answer.get("length"))
    protocol.write_text(ring)
    assert run("witness.py",protocol,"P","Q",4,"--capacity",3).returncode==2
    for source,needle in [
       ("roles A B\nroles B A\nstart end","line 2"),
       ("roles A B\nstart x\nx: A -> B { x: end }\nend: goto x","line 4"),
       ("roles A B C\nstart x\nx: A -> B { off: end, on: y }\ny: B -> C { go: end }","explicit"),
    ]:
        r=run("chorus.py","project","-",stdin=source)
        assert r.returncode==1 and needle in r.stderr,(needle,r.stderr)
        print(r.stderr.strip())
