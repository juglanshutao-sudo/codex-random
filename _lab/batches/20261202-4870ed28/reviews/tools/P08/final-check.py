"""Independent alias diamond; compare explanations with native runtime."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

p = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    source = ("rbase|rb|base terminal,\n cols#71,\n"
              "rleft|left terminal,\n cols#91, use=rb,\n"
              "rright|right terminal,\n use=rb,\n"
              "rdesk|ralias|desk terminal,\n use=rleft, use=rright,\n")
    paths, expected = [], []
    for i, src in enumerate([source, source.replace("use=rleft, use=rright","use=rright, use=rleft")]):
        path = root / f"v{i}.ti"; path.write_text(src); paths.append(path)
        db = root / f"d{i}"; db.mkdir()
        subprocess.run(["tic","-x","-o",db,path],check=True)
        n = subprocess.check_output(["tput","-T","ralias","cols"], env={**os.environ,"TERMINFO":str(db)},text=True)
        expected.append(int(n)); print("native tput",i,repr(n))
    cmd = [sys.executable,"-B",p/"run.py",*paths,"--term","rdesk","--term","ralias","--cap","cols","--explain","--json"]
    raw = subprocess.check_output(cmd,text=True); print("$",*cmd,"\n",raw)
    rows = json.loads(raw)["terminals"]
    assert len(rows) == 2
    for row in rows:
        assert row["queried"]["cols"] == expected
        sides = row["explanations"]["cols"]
        for i, side in enumerate(["before","after"]):
            explanation = sides[side]
            assert explanation["effective"] == expected[i] and explanation["kind"] == "multiple"
            records = {(tuple(w["path"]),w["blocked_by"]) for w in explanation["witnesses"]}
            assert (("rdesk","rright","rbase"),None) in records
            assert (("rdesk","rleft","rbase"),"rleft") in records
