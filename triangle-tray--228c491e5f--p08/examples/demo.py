"""Real CLI run with fourteen paper returns from sixteen synthetic assessors."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys

root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description="合成流程演练：16 名评审，12 份有效、2 张无效、1 人缺席、1 张未回")
p.add_argument("directory",type=Path,help="新建演练目录")
p.add_argument("--correct",type=int,choices=range(13),default=8)
args=p.parse_args()
d=args.directory.resolve()
d.mkdir(mode=0o700)
db=d/"session.db"


def run(*words):
    result=subprocess.run([sys.executable,"-B",str(root/"tray.py"),*map(str,words)],capture_output=True,text=True)
    if result.returncode: raise SystemExit(result.stderr)
    print(result.stdout,end="")
    return result.stdout


run("prepare",db,"--a","柑橘试制 17","--b","柑橘试制 18","--people",16)
run("print",db,d/"print")
with (d/"print/staff/preparation.csv").open(encoding="utf-8") as f:
    trays=list(csv.DictReader(f))
with (d/"answers.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(("card","choice","status","reason"))
    for i,t in enumerate(trays[:12]):
        count=1 if i<args.correct else 2
        pos=next(j for j,s in enumerate(t["order"],1) if t["order"].count(s)==count)
        w.writerow((t["card"],t[f"code{pos}"],"",""))
    double = trays[12]
    w.writerow((double["card"],double["code1"]+"/"+double["code2"],"INVALID","双勾"))
    w.writerow((trays[13]["card"],"","INVALID","已回空白"))
    w.writerow((trays[14]["card"],"ABSENT","",""))
run("check",db,d/"answers.csv")
run("seal",db,d/"answers.csv","--accept-missing")
summary=run("report",db)
(d/"report.txt").write_text(summary,encoding="utf-8")
run("archive",db,d/"staff-only.zip")
