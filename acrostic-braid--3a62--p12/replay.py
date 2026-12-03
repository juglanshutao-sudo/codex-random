"""Run the author's revisions through the real CLI, then verify the print artifacts."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import fitz
from PIL import Image

BASE=Path(__file__).resolve().parent


def run(out):
    out.mkdir(parents=True)
    log=[]
    def cli(*args,code=0):
        argv=[sys.executable,str(BASE/"letters.py"),*map(str,args)]
        res=subprocess.run(argv,text=True,capture_output=True,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
        assert res.returncode==code,(args,res.stdout,res.stderr)
        log.append({"command":["python","letters.py",*[str(x).replace(str(out)+"/","") for x in args]],
                    "exit":code,"output":(res.stdout or res.stderr).strip()})
        return (res.stdout or res.stderr).strip()
    draft=out/"working.json"
    cli("new",draft)
    cli("pin",draft,1,"r1b")
    conflict=json.loads(cli("pin",draft,4,"r4b",code=3))
    assert [r["row"] for r in conflict["rows"]]==[1,4]
    (out/"conflict.json").write_text(json.dumps(conflict,ensure_ascii=False,indent=2)+"\n")
    cli("write",draft,"r4d","岸边那排旧钉拔下来，一枚也能带回家。","钉孔","门牌")
    cli("choose",draft,4,"r4d")
    cli("budget",draft,"器皿",1)
    cli("show",draft)
    cli("export",draft,out/"revision")
    for slug in ("south-bank","crossing","after-water"):
        cli("export",BASE/"examples"/(slug+".json"),out/slug)
    (out/"session.json").write_text(json.dumps(log,ensure_ascii=False,indent=2).replace(str(BASE)+"/","")+"\n")
    sheet=Image.new("RGB",(1012,676),"#ddd9ce")
    for x,name in ((0,"letter"),(512,"proof")):
        with fitz.open(out/"south-bank"/(name+".pdf")) as doc:
            assert len(doc)==1 and "留一只空杯" in doc[0].get_text()
            pix=doc[0].get_pixmap()
            sheet.paste(Image.frombytes("RGB",(pix.width,pix.height),pix.samples),(x,0))
    sheet.save(out/"spread.png")
    print(f"Three original letters, a revised edition, conflict and {len(log)} CLI actions saved in {out}")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("output",type=Path,help="新的输出目录")
    run(p.parse_args().output.resolve())
