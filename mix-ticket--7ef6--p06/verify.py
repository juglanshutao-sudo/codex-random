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
    assert "rounds to zero" in " ".join(build(r, 1, 3, 1)["warnings"])
    print("CLI golden, fractional demo snapshot, split-stage printing, errors and coarse-scale warnings: PASS")
    rng = Random(6106)
    checked = 0
    for _ in range(300):
        share = rng.randrange(101)
        hydration = rng.randrange(40, 101)
        recipe = {"name":"Trial", "flours_pct":{"A":73,"B":27}, "water_pct":hydration,
                  "additions_pct":{"Salt":"1.7"}, "preferment":{"flour_pct":share, "hydration_pct":hydration}}
        step = rng.choice(["0.1","0.25","0.5","1","2"])
        t = build(recipe, rng.randrange(1, 15), str(rng.randrange(31, 999)/10), step)
        rows = t["rows"]
        ideals = [F(row["ideal_g"]) for row in rows]
        weights = [F(row["weigh_g"]) for row in rows]
        assert sum(ideals) == F(t["target_g"])
        assert sum(weights) == F(t["actual_g"]) == F(t["transfer_g"])+F(t["final_additions_g"])
        assert sum(w for w, row in zip(weights, rows) if row["stage"] == "preferment") == F(t["transfer_g"])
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
                       for candidate in itertools.product(*options) if sum(candidate) == target_units)
            assert best == sum(abs(w-i) for w,i in zip(weights,ideals))/F(step)
            checked += 1
    print("300 seeded mass, transfer, hydration and scale-grid checks: PASS")
    print(f"{checked} exhaustive floor/ceiling allocation comparisons (minimum total absolute error): PASS")

if __name__ == "__main__":
    main()
