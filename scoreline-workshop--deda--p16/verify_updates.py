"""Regression checks for representable and unrepresentable tails and date-batched updates."""
import csv
from decimal import Decimal, localcontext
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from scoreline import outcomes, score

ROOT = Path(__file__).resolve().parent


def cli(*args):
    subprocess.run([sys.executable, "-B", ROOT/"scoreline.py", *map(str, args)],
                   check=True, stdout=subprocess.DEVNULL, env={**os.environ,"OPENBLAS_NUM_THREADS":"1"})


def rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def write(path, records):
    with path.open("w", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=records[0])
        w.writeheader()
        w.writerows(records)


def independent_log_win(w, l):
    # Sum P(winner=k) P(loser<k) directly with decimal exponent range.
    # These rare-event fixtures have winner mean <= .04 and loser mean <=1000.
    with localcontext() as ctx:
        ctx.prec = 80
        w, l = map(Decimal.from_float, (w, l))
        pw, pl = (-w).exp(), (-l).exp()
        s, partial = Decimal(0), Decimal(0)
        for k in range(1, 301):
            partial += pl
            pw *= w/k
            s += pw * partial
            pl *= l/k
        return float(s.ln())


with TemporaryDirectory() as folder:
    wd = Path(folder)
    for hg, ag in [(0,99),(99,0)]:
        train = [dict(date=f"2020-01-{d:02d}", season="20",home="H",away="A",home_goals=hg,away_goals=ag) for d in range(1,26)]
        hold = dict(train[-1], date="2020-01-26",home_goals=int(hg<ag),away_goals=int(hg>ag))
        path, run, ticket, receipt = [wd/(str(hg)+s) for s in ("data","run","ticket","receipt")]
        write(path, [*train,hold])
        cli("run","--data",path,"--cutoff",hold["date"],"--out", run)
        cli("predict","--model",run/"model.json","--date",hold["date"],"--home","H","--away","A","--out",ticket)
        cli("record","--input",ticket,"--home-goals",hold["home_goals"],"--away-goals",hold["away_goals"],"--out",receipt)
        pair = json.loads(ticket.read_text())["rates"]
        expected = -independent_log_win(min(pair),max(pair))
        r = rows(run/"predictions.csv")[0]
        nll = json.loads(receipt.read_text())["revisions"][0]["team"]["result_nll"]
        assert abs(expected-nll)<1e-11 and abs(expected-float(r["result_nll"]))<1e-11
        print("PASS rare reversal", hg, ag, "NLL", nll, "decimal", expected)
    for h,a in [(.01,1000.),(1000.,.01)]:
        loss = score(int(h<a),int(h>a),(h,a),outcomes(h,a))["result_nll"]
        assert abs(loss+independent_log_win(min(h,a),max(h,a)))<1e-10
        print("PASS beyond float range",h,a,"finite NLL",loss)

    data = rows(ROOT/"data/matches.csv")
    day = "2023-08-12"
    online = wd/"online"
    cli("online","--data",ROOT/"data/matches.csv","--out",online)
    actual = rows(online/"predictions.csv")
    assert len(actual)==380 and all(r["last_training_date"]<r["date"] for r in actual)
    assert all(int(r["train_n"])==sum(s["date"]<r["date"] for s in data) for r in actual)
    report = json.loads((online/"report.json").read_text())
    expected = json.loads((ROOT/"evidence/online/report.json").read_text())
    for group in ("all","initial_known","initial_cold"):
        for model in ("daily_team","daily_baseline","frozen_team","frozen_baseline"):
            for metric,value in expected[group][model].items():
                assert abs(report[group][model][metric]-value)<1e-7
    print("PASS historical counts for every held-out row; reproduced all four models and both cold strata")
    short = [r if r["date"]!=day else dict(r,home_goals=0,away_goals=0) for r in data if r["date"]<="2023-08-13"]
    path = wd/"perturbed.csv"
    write(path,short)
    cli("online","--data",path,"--out",wd/"short")
    changed = rows(wd/"short/predictions.csv")
    for original,other in zip(actual,changed):
        if original["date"]<=day:
            for key in ["model_id","train_sha256","mu_home","mu_away","p_home","p_draw","p_away","base_mu_home","base_mu_away"]:
                assert original[key]==other[key]
        else:
            assert original["model_id"]!=other["model_id"]
    assert any(r["date"]>day for r in changed)
    print("PASS changed all six same-day outcomes; forecasts change starting the next date only")
