"""Run from the Spool Queue project root."""
import itertools
import json
import subprocess
import sys
import tempfile
from decimal import Decimal, ROUND_CEILING
from pathlib import Path


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    stock = root / "stock.csv"
    jobs = root / "jobs.csv"
    stock.write_text("id,material,color,diameter_mm,net_g,reserve_g\n"
                     "B,PLA,blue,1.75,7.2,1.0\nA,PLA,red,1.75,7.5,1.0\n")
    options = [("first", "*", "6.1", 1), ("blue", "blue", "6.200000", 2),
               ("rush", "red", "6.400001", 3), ("over", "red", "6.500001", 3)]
    jobs.write_text("id,material,color,diameter_mm,grams,priority\n" +
                    "".join(f"{i},PLA,{c},1.75,{g},{p}\n" for i,c,g,p in options))
    weights = [int((Decimal(g) * 10).to_integral_value(rounding=ROUND_CEILING)) for _,_,g,_ in options]
    valid = []
    for choice in itertools.product(["A", "B", "~"], repeat=len(options)):
        remaining = {"A": 65, "B": 62}
        score = [0, 0, 0, 0]
        for place, (_, color, _, priority), mass in zip(choice, options, weights):
            if place == "~":
                continue
            if color not in ["*", {"A": "red", "B": "blue"}[place]] or mass > remaining[place]:
                break
            remaining[place] -= mass
            score[priority - 1] += 1
            score[-1] += mass
        else:
            valid.append((choice, tuple(score)))
    baseline = max(valid, key=lambda item: item[1])[0]
    def run(*args):
        return subprocess.run([sys.executable, "-B", "spool_plan.py", stock, jobs, *args],
                              capture_output=True, text=True)
    assert run().returncode == 2
    for index, (name, _, _, _) in enumerate(options):
        result = run("--slicer-precision", "--force", name)
        assert result.returncode == 0, result.stderr
        report = json.loads(result.stdout)
        pool = [(x,s) for x,s in valid if x[index] != "~"]
        if pool:
            expect = max(pool, key=lambda item: (*item[1], sum(a == b for a,b in zip(item[0], baseline))))[0]
            placements = {v["job"]: v["spool"] for v in report["alternative"]["assignments"]}
            actual = tuple(placements.get(k,"~") for k,_,_,_ in options)
            assert actual == expect, (actual, expect)
            print(name, actual, report["delta"])
        else:
            assert report["status"] == "infeasible" and report["alternative"] is None
            print(name, report["witness"])
        assert [Decimal(v["planned_g"])*10 for v in report["slicer_intake"]] == weights
