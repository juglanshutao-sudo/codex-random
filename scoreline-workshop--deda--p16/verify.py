"""Reproduce artifacts and exercise the file-based workflow in a scratch directory."""
import csv
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
def read(path):
    return json.loads(path.read_text())
def cli(*args, succeeds=True):
    p = subprocess.run([sys.executable, ROOT/"scoreline.py", *map(str,args)], capture_output=True,
                       text=True, env={**os.environ,"OPENBLAS_NUM_THREADS":"1"})
    assert p.returncode == (0 if succeeds else 2), (args,p.stdout,p.stderr)
def check(value, label):
    assert value, label
    print("PASS", label)
with TemporaryDirectory() as tmp:
    wd = Path(tmp)
    data = ROOT/"data/matches.csv"
    run = wd/"run"
    cli("run","--data",data,"--out",run)
    model = read(run/"model.json")
    report = read(run/"report.json")
    given = read(ROOT/"evidence/demo/report.json")
    check(report["train_n"] == report["test_n"] == 380 and report["cold_matches"] == 108, "chronological split, 380+380 and 108 cold fixtures")
    check(all(math.isclose(report[m][k],given[m][k],abs_tol=1e-7) for m in ["team","baseline"] for k in given[m]), "six held-out metrics reproduced")
    with (run/"predictions.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    check(len(rows) == 380 and all(r["model_id"]==model["model_id"] for r in rows), "all 380 rows link to frozen model")
    cli("train","--data",data,"--cutoff","2024-05-20","--out",wd/"latest.json")
    check(read(wd/"latest.json")["train_n"]==760, "prospective fit includes all 760 completed games")
    cli("run","--data",data,"--out",run,succeeds=False)
    ticket = wd/"fixture.json"
    pred = ["predict","--model",run/"model.json","--home","Burnley FC","--away","Manchester City FC"]
    cli(*pred,"--date","2023-08-11","--grid","0","--out",ticket)
    fixture = read(ticket)
    check(fixture["cold"]==["Burnley FC"] and math.isclose(sum(fixture["home_draw_away"]),1), "cold team and full result mass")
    check(math.isclose(fixture["grid_home_rows_away_columns"][0][0]+fixture["outside_grid"],1), "zero-width display plus explicit tail")
    cli(*pred,"--date","2023-07-31","--out",wd/"bad",succeeds=False)
    previous = wd/"entry"
    cli("record","--input",ticket,"--home-goals",1,"--away-goals",3,"--out",previous)
    corrected=wd/"corrected"
    cli("record","--input",previous,"--home-goals",0,"--away-goals",3,"--out",corrected)
    receipt=read(corrected)
    check(receipt["fixture"]==fixture and len(receipt["revisions"])==2 and math.isclose(receipt["revisions"][1]["team"]["score_nll"],float(rows[0]["score_nll"])), "reopened correction, outside-grid score agrees with archived match")
    cli("record","--input",ticket,"--home-goals",-1,"--away-goals",0,"--out",wd/"bad",succeeds=False)
    altered = wd/"tampered"
    altered.write_text(json.dumps({**fixture,"rates":[1,1]}))
    cli("record","--input",altered,"--home-goals",1,"--away-goals",1,"--out",wd/"bad",succeeds=False)
    check(not (wd/"bad").exists(), "date, goals and integrity errors leave no output")
    raw = data.read_text()
    edited = wd/"edited.csv"
    edited.write_text(raw.replace("Burnley FC,Manchester City FC,0,3","Burnley FC,Manchester City FC,1,3"))
    cli("run","--data",edited,"--out",wd/"later")
    later = read(wd/"later/report.json")
    check(later["model_id"]==report["model_id"] and later["team"]!=report["team"], "held-out correction changes scores only")
    edited.write_text(raw.replace("Crystal Palace FC,Arsenal FC,0,2","Crystal Palace FC,Arsenal FC,1,2"))
    cli("run","--data",edited,"--out",wd/"refit")
    check(read(wd/"refit/report.json")["model_id"]!=report["model_id"], "training correction creates a new fit")
    edited.write_text(raw+raw.splitlines()[1]+"\n")
    cli("run","--data",edited,"--out",wd/"bad",succeeds=False)
    check(not (wd/"bad").exists(), "duplicate fixture rejected")
