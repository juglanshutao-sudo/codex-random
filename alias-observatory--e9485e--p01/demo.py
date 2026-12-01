"""Replay the failure example through the public CSV/JSON CLI, two nights in succession."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def read(path):
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


def replay(out):
    out.mkdir(parents=True, exist_ok=True)
    source = ROOT/"examples"
    history = source/"history.csv"
    records = read(history)
    outcomes = {float(r["time"]): r for r in read(source/"simulated_outcomes.csv")}
    events = []

    def plan(*args):
        cmd = [sys.executable, str(ROOT/"plan.py"), str(history), "--frequencies", ".22", ".78", *args]
        return json.loads(subprocess.run(cmd, check=True, capture_output=True, text=True).stdout)

    for night in (1, 2):
        suggestion = plan("--slots", str(source/f"night{night}.csv"))
        (out/f"recommendation_{night}.json").write_text(json.dumps(suggestion, indent=2)+"\n")
        observed = outcomes[suggestion["recommended_time"]]
        records.append(observed)
        events.append({"night": night, "before": suggestion["preferred_frequency"],
                       "observed": {k:float(v) for k,v in observed.items()}})
        history = out/f"history_after_{night}.csv"
        with history.open("w", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=["time","value","sigma"])
            writer.writeheader()
            writer.writerows(records)
    result = {"synthetic_seed": 41009, "truth_cycles_per_day": .78,
              "events":events, "final":plan()}
    (out/"result.json").write_text(json.dumps(result, indent=2)+"\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    print(json.dumps(replay(parser.parse_args().out), indent=2))
