"""Rehearse an editor's two saved review rounds in a new local folder."""
import argparse
import csv
from pathlib import Path
import subprocess
import sys
from folio import csv_out

BASE = Path(__file__).resolve().parent


def run(*args):
    subprocess.run([sys.executable,"-B",str(BASE/"folio.py"),*map(str,args)],check=True)


def read(path):
    with path.open(encoding="utf-8",newline="") as f:
        return list(csv.DictReader(f))


def demo(folder):
    folder.mkdir(parents=True)
    d = BASE/"data"
    model, case = folder/"model.json",folder/"guild.case"
    run("train",d/"train_L.csv",d/"train_R.csv",d/"labels.csv",model)
    run("open",model,d/"heldout_L.csv",d/"heldout_R.csv",case)
    run("review",case,folder/"round-0.csv")
    rows = read(folder/"round-0.csv")
    chosen = next(r for r in rows if r["suggested"]=="yes" and r["conflict"]=="no")
    key = chosen["left_id"], chosen["right_id"]
    rival = next(r for r in rows if r["suggested"]=="no" and r["conflict"]=="yes" and r["left_id"]!=key[0])
    chosen.update(decision="accept",note="Compared both transcribed source locators.")
    rival.update(decision="reject",note="Training exercise: editor declined this alternative.")
    csv_out(folder/"edits-1.csv",rows[0].keys(),[chosen,rival])
    run("apply",case,folder/"edits-1.csv","--editor","Catalog desk")
    run("export",case,folder/"release-1")
    run("review",case,folder/"round-1.csv")
    rows = read(folder/"round-1.csv")
    reopened = next(r for r in rows if (r["left_id"],r["right_id"])==key)
    reopened.update(decision="pending",note="Second read requested before publication.")
    csv_out(folder/"edits-2.csv",rows[0].keys(),[reopened])
    run("apply",case,folder/"edits-2.csv","--editor","Second reader")
    run("export",case,folder/"release-2")
    assert len(read(folder/"release-1"/"links.csv"))==1
    assert len(read(folder/"release-2"/"links.csv"))==0
    assert len(read(folder/"release-2"/"history.csv"))==3
    print("Verified reopen and three source-traced events in",folder)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("new_folder",type=Path)
    demo(p.parse_args().new_folder)
