"""Verify the CLI and exact allocation. Run from any working directory."""
import itertools
import json
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile
from fractions import Fraction as F
from mix_ticket import build

ROOT = Path(__file__).resolve().parent

def cli(*args, success=True):
    proc = subprocess.run([sys.executable, ROOT/"mix_ticket.py", *args], capture_output=True, text=True)
    assert proc.returncode == (0 if success else 2), proc.stderr
    return proc.stdout if success else proc.stderr

def main():
    country = ROOT/"examples/country.json"
    args = [country, "--pieces", "4", "--piece-g", "430"]
    golden = json.loads(cli(*args, "--json"))
    assert [r["weigh_g"] for r in golden["rows"]] == ["200", "200", "800", "500", "20"]
    assert (golden["transfer_g"], golden["final_additions_g"], golden["realized_water_pct"]) == ("400", "1320", "70")
    for stage, other in [("preferment", "FINAL MIX"), ("final", "PREFERMENT •")]:
        assert other not in cli(*args, "--stage", stage)
    rye = ROOT/"examples/rye.json"
    rye_text = cli(rye, "--pieces", "13", "--piece-g", "93.7", "--scale-g", "0.5")
    assert rye_text == (ROOT/"evidence/rye-ticket.txt").read_text()
    assert "formula" in cli("--help")
    for flags in [("--scale-g", "0"), ("--piece-g", "-10"), ("--pieces", "1.5"), ("--piece-g", "1e100")]:
        cli(*args, *flags, success=False)
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)/"recipe.json"
        for contents in ["{", '{"foo":1,"foo":2}', '{"foo":1}']:
            tmp.write_text(contents)
            cli(tmp, *args[1:], success=False)
    r = json.loads(country.read_text())
    r["preferment"]["hydration_pct"] = 400
    try:
        build(r, 1, 1, 1)
    except ValueError as exc:
        assert "more flour or water" in str(exc)
    else:
        raise AssertionError("negative final water accepted")
    r = json.loads(country.read_text())
    coarse = ROOT/"examples/coarse.json"
    coarse_args = [coarse, "--pieces", "1", "--piece-g", "8"]
    actual = json.loads(cli(*coarse_args, "--json"))
    assert [row["units"] for row in actual["rows"]] == [1,1,3,3]
    assert actual["realized_preferment_water_pct"] == "100"
    assert actual["preferment_water_pct"] == "150" and actual["row_absolute_error_g"] == "2"
    assert actual == json.loads((ROOT/"evidence/v2-coarse.json").read_text())
    assert "at least 4 units" in cli(*coarse_args, "--piece-g", "3", success=False)
    one_row = {"name":"Flour", "flours_pct":{"Flour":100}, "water_pct":0,
               "additions_pct":{}, "preferment":{"flour_pct":0, "hydration_pct":100}}
    try:
        build(one_row, 10, "0.2", 1)
    except ValueError as exc:
        assert "positive pieces" in str(exc)
    else:
        raise AssertionError("zero-weight pieces issued")
    rye_division = json.loads(cli(rye, "--pieces", "13", "--piece-g", "93.7", "--scale-g", "0.5", "--json"))["division"]
    assert rye_division == [{"count":8,"piece_g":"93.5"},{"count":5,"piece_g":"94"}]
    print("CLI golden, fractional demo snapshot, split-stage printing, errors and coarse-scale refusal and balanced division: PASS")
    rng = Random(6106)
    checked = rejected = 0
    for _ in range(300):
        share = rng.randrange(101)
        hydration = rng.randrange(40, 101)
        recipe = {"name":"Trial", "flours_pct":{"A":73,"B":27}, "water_pct":hydration,
                  "additions_pct":{"Salt":"1.7"}, "preferment":{"flour_pct":share, "hydration_pct":hydration}}
        step = rng.choice(["0.1","0.25","0.5","1","2"])
        count = rng.randrange(1, 15)
        piece = str(rng.randrange(31, 999)/10)
        try:
            t = build(recipe, count, piece, step)
        except ValueError as exc:
            assert "positive rows" in str(exc)
            total = count*F(piece)
            flour = total/(1+F(hydration,100)+F(17,1000))
            components = [flour * F(factor,100)*F(pct,100)
                          for factor in (share,100-share) for pct in (73,27,hydration)]
            components += [flour*F(17,1000)]
            budget = int(total/F(step)+F(1,2))
            floors = [max(int(q/F(step)),1) for q in components if q]
            assert sum(floors) > budget
            rejected += 1
            continue
        rows = t["rows"]
        ideals = [F(row["ideal_g"]) for row in rows]
        weights = [F(row["weigh_g"]) for row in rows]
        assert sum(ideals) == F(t["target_g"])
        assert sum(weights) == F(t["actual_g"]) == F(t["transfer_g"])+F(t["final_additions_g"])
        assert sum(w for w, row in zip(weights, rows) if row["stage"] == "preferment") == F(t["transfer_g"])
        assert all(w > 0 for w in weights)
        assert sum(g["count"] for g in t["division"]) == count
        assert sum(g["count"]*F(g["piece_g"]) for g in t["division"]) == sum(weights)
        assert max(F(g["piece_g"]) for g in t["division"])-min(F(g["piece_g"]) for g in t["division"]) <= F(step)
        assert all(w == F(step)*row["units"] for w,row in zip(weights,rows))
        assert abs(sum(weights)-sum(ideals)) <= F(step)/2
        actual_water = sum(w for w,row in zip(weights,rows) if row["kind"] == "water")
        actual_flour = sum(w for w,row in zip(weights,rows) if row["kind"] == "flour")
        assert 100*actual_water/actual_flour == F(t["realized_water_pct"])
        if checked < 80:
            quotas = [x/F(step) for x in ideals]
            options = [[int(x)] if x.denominator == 1 else [int(x), int(x)+1] for x in quotas]
            target_units = sum(w/F(step) for w in weights)
            best = min(sum(abs(n-q) for n,q in zip(candidate,quotas))
                       for candidate in itertools.product(*options) if min(candidate) >= 1 and sum(candidate) == target_units)
            assert best == sum(abs(w-i) for w,i in zip(weights,ideals))/F(step)
            checked += 1
    print(f"300 seeded orders: {300-rejected} conserved tickets and {rejected} independently proved infeasible: PASS")
    template = json.loads(coarse.read_text())
    feasible = impossible = 0
    for grams in range(1, 25):
        # From the independent fixture derivation: 5%, 7.5%, 45%, 42.5%.
        ideals = [F(grams)*q for q in (F(1,20), F(3,40), F(9,20), F(17,40))]
        ranges = [range(max(1, int(q)), -(-q.numerator // q.denominator)+1) for q in ideals]
        alternatives = [v for v in itertools.product(*ranges) if sum(v) == grams]
        if not alternatives:
            cli(coarse, "--pieces", "1", "--piece-g", str(grams), success=False)
            impossible += 1
            continue
        coarse_ticket = build(template, 1, grams, 1)
        oracle = min(sum(abs(w-q) for w,q in zip(v, ideals)) for v in alternatives)
        assert F(coarse_ticket["row_absolute_error_g"]) == oracle
        feasible += 1
    print(f"Coarse fixture exhaustive sweep 1–24 g: {feasible} optimal tickets and {impossible} refusals: PASS")
    print(f"{checked} exhaustive floor/ceiling allocation comparisons (minimum total absolute error with all positive rows retained): PASS")

if __name__ == "__main__":
    main()
