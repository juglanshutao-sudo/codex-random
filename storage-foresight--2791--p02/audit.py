"""Rebuild V1 output in isolation and verify published data, scores, and row counts."""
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


if __name__ == "__main__":
    verify()
