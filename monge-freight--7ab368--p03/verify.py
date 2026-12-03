"""Check certificates with elementary arithmetic; replay registered evidence."""
import csv
from itertools import product
import json
from math import comb
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile

from freight import analyze, parse_case

ROOT = Path(__file__).resolve().parent


def cli(*args, code=0):
    p = subprocess.run([sys.executable, "-B", *map(str, args)], cwd=ROOT,
                       capture_output=True, text=True)
    assert p.returncode == code, (p.args, p.stderr)
    return p


def check_certificate(result):
    case = result["input"]
    a, b, costs = case["supply"], case["demand"], case["costs"]
    for key in ("optimum", "northwest"):
        t = result[key]["table"]
        assert list(map(sum, t)) == list(a)
        assert list(map(sum, zip(*t))) == list(b)
        assert all(type(x) is int and x >= 0 for row in t for x in row)
        assert sum(t[i][j]*c for i, row in enumerate(costs) for j, c in enumerate(row)) == result[key]["cost"]
    t = [list(row) for row in result["northwest"]["table"]]
    total = result["northwest"]["cost"]
    for step in result["cycle_path"]:
        assert step["cost_before"] == total
        cells = step["cells"]
        assert 4 <= len(cells) <= 2*min(len(a),len(b)) and len(cells)%2==0
        assert len(set((v["row"],v["col"]) for v in cells))==len(cells)
        assert step["units"]>0
        for cell in cells:
            i,j,d = cell["row"],cell["col"],cell["change_per_unit"]
            assert d in (-1,1)
            t[i][j] += d*step["units"]
            assert t[i][j]>=0
        assert list(map(sum,t))==list(a) and list(map(sum,zip(*t)))==list(b)
        new = sum(q*c for row,rate in zip(t,costs) for q,c in zip(row,rate))
        assert new==step["cost_after"] and new<=total
        total = new
    assert t == [list(row) for row in result["optimum"]["table"]]
    u, v = result["dual"]["row"], result["dual"]["col"]
    assert all(u[i]+v[j] <= c for i, row in enumerate(costs) for j, c in enumerate(row))
    assert sum(x*y for x, y in zip(a, u)) + sum(x*y for x, y in zip(b, v)) == result["optimum"]["cost"] == result["dual"]["value"]


def verify():
    data = json.loads((ROOT / "examples/tariff.json").read_text())
    for new, gap in (([1, 2, 4], 0), ([2, 2, 3], 2), ([3, 2, 2], 4)):
        result = json.loads(cli("freight.py", "examples/tariff.json", "--supply", *new).stdout)
        assert result["gap"] == gap
        check_certificate(result)
    for example in ("tariff", "cycle", "four-cycle"):
        output = cli("freight.py", f"examples/{example}.json").stdout
        assert output == (ROOT / f"evidence/v2/{example}.json").read_text()
    cycle = json.loads((ROOT / "evidence/cycle.json").read_text())
    assert cycle["gap"] == 3 and cycle["improving_rectangles"] == []
    four = json.loads((ROOT/"evidence/v2/four-cycle.json").read_text())
    assert four["gap"]==12 and not four["improving_rectangles"]
    assert len(four["cycle_path"])==1 and len(four["cycle_path"][0]["cells"])==8
    check_certificate(four)
    assert "供需总量" in cli("freight.py", "examples/unbalanced.json", code=2).stderr
    for bad in ({"demand": []}, {"supply": [True, 2, 4]}, {"supply": [-1, 4, 4]},
                {"costs": [[0], [0], [0]]}, {"demand": [1, 2, 4.0]}, {"unexpected": 1},
                {"supply": [13], "demand": [13], "costs": [[0]]}):
        try:
            parse_case(data | bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    rng = Random(307)
    for _ in range(100):
        m, n = rng.randint(1, 4), rng.randint(1, 4)
        a, b = [0]*m, [0]*n
        for _ in range(rng.randint(0, 12)):
            a[rng.randrange(m)] += 1
            b[rng.randrange(n)] += 1
        costs = [[rng.randint(-9, 9) for _ in b] for _ in a]
        result = analyze(*parse_case({"supply": a, "demand": b, "costs": costs}))
        check_certificate(result)
    for case,cell,query in (("sensitivity",(2,2),"5/2"),("tied-rates",(1,1),"2")):
        output = cli("tariffs.py",f"examples/{case}.json","--cell",*cell,"--at",query).stdout
        assert output == (ROOT/f"evidence/v3/{case}.json").read_text()
    tied = json.loads((ROOT/"evidence/v3/tied-rates.json").read_text())
    assert tied["query"]["equal_best_tables"]==4 and tied["query"]["volumes"]==[0,1,2]
    assert any(b["units"]==1 and b["start"]==b["end"]=="2" for b in tied["bands"])
    sensitivity = json.loads((ROOT/"evidence/v3/sensitivity.json").read_text())
    assert [q["fee"] for q in sensitivity["boundaries"]]==["0","2","8"]
    assert sensitivity["query"]["optimum_cost"]=="9/2" and sensitivity["query"]["gap"]=="1/2"
    cli("tariffs.py","examples/tariff.json","--cell",3,0,code=2)
    cli("tariffs.py","examples/tariff.json","--cell",1,1,"--at","-1/2",code=2)
    assert cli("tariff_study.py").stdout == (ROOT/"evidence/v3/tariff-study.json").read_text()
    assert cli("draw_example.py").stdout == (ROOT/"evidence/v3/sensitivity.svg").read_text()
    with tempfile.TemporaryDirectory() as out:
        cli("experiment.py", out)
        for name in ("summary.json", "sweep.csv"):
            assert (Path(out)/name).read_bytes() == (ROOT/"evidence"/name).read_bytes(), name
    with (ROOT/"evidence/sweep.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 7*63*2
    for r in rows:
        n = int(r["mass"])
        expected = comb(n+2, 2)**2 if r["stratum"] == "all" else comb(n-1, 2)**2
        assert int(r["cases"]) == expected
    assert cli("evidence/v0_probe.py").stdout == (ROOT/"evidence/v0.json").read_text()
    print("PASS  V0 pilot, margin replay, cycle control, invalid inputs, 100 dual and stepwise cycle certificates, full sweep (309141 cases; 882 strata), 1314 fee envelopes and 4008 exact rate/tie comparisons")


if __name__ == "__main__":
    verify()
