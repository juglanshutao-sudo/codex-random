"""Author's deliberate alternate final image; all edits go through the CLI."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import fitz


BASE=Path(__file__).resolve().parent


def replay(directory):
    directory.mkdir()
    draft=directory/"retained.json"
    log=[]
    def call(cmd,*args):
        command=[sys.executable,str(BASE/"letters.py"),cmd,str(draft),*map(str,args)]
        r=subprocess.run(command,capture_output=True,text=True,
                         env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
        assert r.returncode==0,r.stderr
        log.append({"action":cmd,"arguments":[str(x).replace(str(directory),"OUT") for x in args],
                    "draft_sha256":hashlib.sha256(draft.read_bytes()).hexdigest()})
        return r.stdout
    call("new")
    call("choose",4,"r4b")
    report=json.loads(call("rehearse",1,"r1b","--pick",2,"--edition",directory/"edition"))
    assert log[-1]["draft_sha256"]==log[-2]["draft_sha256"]
    assert (report["minimum_changes"],len(report["choices"]))==(2,2)
    assert report["displacements"][0]["keeping"]=="impossible"
    src=directory/"edition"
    with fitz.open(src/"comparison.pdf") as doc:
        assert len(doc)==1
        page=doc[0]
        sample=page.get_text()
        for text in ("同成本方案 2 种","若保留原句","岸边的狗","灯芯","第 1、4 行"):
            assert text in sample,(text,sample)
        page.get_pixmap(matrix=fitz.Matrix(1.3,1.3)).save(directory/"comparison.png")
    (directory/"operations.json").write_text(json.dumps(log,ensure_ascii=False,indent=2)+"\n")
    print("两种同成本改法。已选第二种；旧稿保留。"+str(directory/"comparison.png"))


if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("new_directory",type=Path)
    replay(p.parse_args().new_directory.resolve())
