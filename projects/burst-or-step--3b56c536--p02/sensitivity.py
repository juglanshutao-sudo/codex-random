"""Measure when a transient pays for two fitted boundaries as penalty and cap vary."""
import argparse
import csv
import gzip
import io
import json
import math
from pathlib import Path

from segment import fit
from study import record, score, validate


def sweep(protocol, out):
    validate(protocol)
    out.mkdir(parents=True, exist_ok=False)
    (out/"protocol.json").write_text(json.dumps(protocol, indent=2)+"\n")
    columns = ["penalty","cap","pulse_level","duration","seed","event_hit","persistent_hit","extra_cuts"]
    results = []
    with (out/"observations.csv.gz").open("wb") as binary:
        with gzip.GzipFile(filename="", fileobj=binary, mode="wb", mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding="utf-8", newline="") as stream:
                writer = csv.writer(stream, lineterminator="\n")
                writer.writerow(columns)
                for penalty in (2, 4, 6):
                    for cap in (1, 2.25, 4):
                        for pulse in protocol["pulse_levels"]:
                            saved = {}
                            for duration in range(1, 13):
                                hits = []
                                for seed in range(protocol["seed_start"], protocol["seed_start"]+protocol["seed_count"]):
                                    sample = record(protocol, seed, duration, pulse)
                                    fitted = fit(sample["samples"], sample["levels"], penalty,
                                                 protocol["min_length"], cap)
                                    sc = score(protocol, fitted, "artifact", duration, pulse)
                                    hits.append(sc["event_hit"])
                                    writer.writerow([penalty,cap,pulse,duration,seed,sc["event_hit"],sc["step_hit"],sc["extra_cuts"]])
                                saved[duration] = sum(hits)/len(hits)
                            empirical = next((i for i, rate in saved.items() if rate>=.5), "")
                            unit_loss = min((pulse-protocol["step_levels"][0])**2,cap)
                            ideal = math.floor(2*penalty/unit_loss)+1
                            results.append([penalty,cap,pulse,empirical,ideal])
    with (out/"thresholds.csv").open("w", newline="") as stream:
        w=csv.writer(stream,lineterminator="\n")
        w.writerow(["penalty","cap","pulse_level","first_majority_tested","isolated_noiseless_two_cut_prediction"])
        w.writerows(results)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="new output directory")
    args = parser.parse_args()
    settings = json.loads(Path(__file__).with_name("protocol.json").read_text())
    sweep(settings,args.out)
