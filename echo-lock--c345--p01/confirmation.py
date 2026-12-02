"""Run the prespecified independent confirmation of the original primary condition."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import stdev
from echo_lock import estimate, synth

FIRST_SEED = 920270000000
COUNT = 16384


def run(directory):
    directory.mkdir(parents=True, exist_ok=True)
    differences = []
    hits = dict(raw=0, phat=0)
    echoes = dict.fromkeys(hits, 0)
    errors = dict.fromkeys(hits, 0)
    with (directory / "confirmation.csv").open("w", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(["seed", "direct", "echo", "raw", "phat"])
        for seed in range(FIRST_SEED, FIRST_SEED + COUNT):
            ref, obs, direct, echo = synth("ar95", 8, 0.8, seed)
            estimates = estimate(ref, obs)
            writer.writerow([seed, direct, echo, estimates["raw"], estimates["phat"]])
            matched = {}
            for method, lag in estimates.items():
                error = abs(lag - direct)
                matched[method] = int(error <= 1)
                hits[method] += matched[method]
                echoes[method] += int(abs(lag - echo) <= 1)
                errors[method] += error
            differences.append(matched["phat"] - matched["raw"])
    gain = sum(differences) / COUNT
    half_width = 1.96 * stdev(differences) / math.sqrt(COUNT)
    result = dict(n=COUNT, seed_start=FIRST_SEED, seed_end=FIRST_SEED+COUNT-1,
                  raw_only=differences.count(-1), tied=differences.count(0),
                  phat_only=differences.count(1), hits=hits, echo_locks=echoes,
                  total_absolute_error=errors, gain=gain,
                  interval=[gain-half_width, gain+half_width])
    (directory / "confirmation.json").write_text(json.dumps(result, indent=2)+"\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    print(json.dumps(run(parser.parse_args().out), ensure_ascii=False, indent=2))
