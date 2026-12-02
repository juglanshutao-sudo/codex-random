"""Rebuild all experiment outputs in isolation and audit water, scores and fold separation."""
import csv
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent


def run(*args):
    return subprocess.run([sys.executable, *map(str, args)], cwd=BASE, check=True, capture_output=True)


def load(path):
    with path.open() as src:
        return list(csv.DictReader(src))


def verify():
    assert run("data/make_seasons.py").stdout == (BASE/"data/seasons.csv").read_bytes()
    assert run("probe.py").stdout == (BASE/"evidence/v0.csv").read_bytes()
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        run("study.py", "--output", out, "--sweep")
        for name in ("ledger.csv", "summary.csv", "sensitivity.csv"):
            assert (out/name).read_bytes() == (BASE/"evidence/results"/name).read_bytes(), name
        summaries = load(out/"summary.csv")
        ledger = load(out/"ledger.csv")
        families = Counter()
        grouped = {}
        for row in summaries:
            grouped.setdefault(row["scenario"], {})[row["strategy"]] = row
        for name, rows in grouped.items():
            oracle, rolling, reserve = (rows[s] for s in ("oracle", "rolling", "reserve"))
            assert float(oracle["score_mwh_eq"]) >= max(float(rolling["score_mwh_eq"]), float(reserve["score_mwh_eq"]))
            regime = name.split("/")[0]
            if regime == "announced":
                families["announced_favorable"] += (int(rolling["spill_m3"]) < int(reserve["spill_m3"])
                                                    and float(rolling["energy_mwh"]) > float(reserve["energy_mwh"]))
            if regime == "false-alarm":
                families["false_alarm_shortage"] += int(rolling["shortage_m3"]) > int(reserve["shortage_m3"])
        for r in ledger:
            assert int(r["start_units"])+int(r["inflow_units"]) == sum(
                int(r[k]) for k in ("supplied_units", "end_units", "turbine_units", "spill_units"))
        assert len(grouped) == 24 and len(summaries) == 72 and len(ledger) == 1728
        print("data generation, V0 and three experiment CSVs: byte-identical")
        print(f"{len(grouped)} paired scenarios: oracle score bound holds")
        print(f"{len(ledger)} daily rows: exact integer volume balance")
        print(f"announced flood: less spill and more generation in {families['announced_favorable']}/8")
        print(f"false alarm: rolling shortage exceeds reserve in {families['false_alarm_shortage']}/8")



def verify_research():
    with tempfile.TemporaryDirectory() as tmp:
        for stage in ("v2", "v3"):
            dest = Path(tmp)/stage
            run("research.py", stage, "--output", dest)
            expected = BASE/"evidence"/stage
            assert {p.name for p in expected.glob("*.csv")} == {p.name for p in dest.glob("*.csv")}
            for produced in dest.iterdir():
                assert produced.read_bytes() == (expected/produced.name).read_bytes(), produced.name
        v3 = Path(tmp)/"v3"
        training = load(v3/"training-grid.csv")
        raw = load(v3/"heldout-scores.csv")
        folded = {(r["scenario"],r["policy"]): r for r in raw}
        for r in raw:
            name = r["scenario"]
            family, seed = name.split("/")
            assert family == r["held_regime"] and 8 <= int(seed) <= 15
            assert float(r["score_mwh_eq"]) <= float(folded[name, "oracle"]["score_mwh_eq"])
        for fold in {r["held_regime"] for r in raw}:
            for policy, parameter in (("rolling", "fitted_bias_units"), ("reserve", "fitted_reserve_units")):
                totals = {}
                count = Counter()
                for r in training:
                    if (r["held_regime"],r["policy"]) != (fold,policy):
                        continue
                    family, seed = r["training_scenario"].split("/")
                    assert family != fold and 0 <= int(seed) < 8
                    k = int(r["setting_units"])
                    count[k] += 1
                    totals[k] = totals.get(k, 0) + round(float(r["score_mwh_eq"])*1_000_000)
                assert set(count.values()) == {16}
                winner = min(k for k in totals if totals[k] == max(totals.values()))
                for r in raw:
                    if (r["held_regime"],r["policy"]) == (fold,policy+"-fit"):
                        assert int(r[parameter]) == winner
        for r in load(v3/"heldout-deltas.csv"):
            a,b = (folded[r["scenario"],r[k]] for k in ("left","right"))
            for key in ("score_mwh_eq", "energy_mwh", "spill_m3", "shortage_m3"):
                assert round(float(a[key])-float(b[key]), 6) == float(r["delta_"+key])
        windows = load(v3/"window-control.csv")
        assert len(windows) == 24*4*3
        for r in windows:
            score = float(r["score_mwh_eq"])
            assert score <= float(folded[r["scenario"], "oracle"]["score_mwh_eq"])
            if r["horizon_days"] == "4" and r["truncated_penalty_mwh_eq_per_cell"] == "0.5":
                assert score == float(folded[r["scenario"],"rolling-v1"]["score_mwh_eq"])
        print("V2 and V3: 8 CSV files byte-identical; disjoint fit/test families and seeds in 3 folds")
        print("24 holdouts: 120 scores, 72 paired effects, 288 window controls; upper bounds and fits verified")


if __name__ == "__main__":
    verify()
    verify_research()
