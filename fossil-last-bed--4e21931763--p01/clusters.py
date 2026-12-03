"""Uniform marginals, shared sampling events. Compare specimens with fixed event representatives."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
from random import Random

from lastbed import Profile, analyze
from study import wilson


def specimens(centers, per_event, offset):
    return [[(u + j*offset) % 1 for j in range(per_event)] for u in centers]


def run(config, dest):
    n = config["specimens"]
    repeats = config["repeats"]
    alpha = config["alpha"]
    truth = config["truth_m"]
    top = config["top_m"]
    q_all = alpha**(1/n)
    aggregate = []
    witnesses = []
    dest.mkdir(parents=True, exist_ok=True)
    with (dest/"cluster-outcomes.csv.gz").open("wb") as binary, gzip.GzipFile(filename="", fileobj=binary, mode="wb", mtime=0) as compressed, io.TextIOWrapper(compressed, newline="") as raw:
        writer = csv.writer(raw, lineterminator="\n")
        writer.writerow(["independent_events", "offset", "seed", "all_covered", "one_per_event_covered",
                         "all_outside", "one_per_event_outside"])
        for k in config["independent_events"]:
            m = n//k
            q_event = alpha**(1/k)
            for delta in config["offsets"]:
                if n % k or delta < 0 or delta > 1-q_all or (m-1)*delta >= q_all:
                    raise ValueError("event counts or arc overlaps outside this design")
                hits_all = hits_first = 0
                outside_all = outside_first = 0
                witness = None
                for i in range(repeats):
                    seed = config["seed"] + i
                    rng = Random(seed)
                    centers = [rng.random() for _ in range(k)]
                    groups = specimens(centers, m, delta)
                    max_all = max(max(group) for group in groups)
                    hit_all = max_all >= q_all
                    max_first = max(centers)
                    hit_first = max_first >= q_event
                    open_all = max_all * truth > top * q_all
                    open_first = max_first * truth > top * q_event
                    hits_all += hit_all
                    hits_first += hit_first
                    outside_all += open_all
                    outside_first += open_first
                    writer.writerow([k, delta, seed, int(hit_all), int(hit_first), int(open_all), int(open_first)])
                    if witness is None and hit_first and not hit_all:
                        profile = Profile(((0, top, 1),))
                        bed_heights = [[truth*u for u in group] for group in groups]
                        all_heights = [z for group in bed_heights for z in group]
                        witness = dict(independent_events=k, offset=delta, seed=seed, truth_m=truth,
                                       all_heights_by_event_m=bed_heights,
                                       all_upper=analyze(profile, all_heights)["upper"]["effort"],
                                       first_upper=analyze(profile, [g[0] for g in bed_heights])["upper"]["effort"])
                if witness is not None:
                    witnesses.append(witness)
                for method, hits, outside, exact in [
                    ("all_specimens", hits_all, outside_all, 1-(q_all-(m-1)*delta)**k),
                    ("one_per_event", hits_first, outside_first, 1-alpha)
                ]:
                    low, high = wilson(hits, repeats)
                    aggregate.append(dict(independent_events=k, specimens=n, offset=delta, method=method,
                                          covered=hits, repeats=repeats, coverage=hits/repeats,
                                          exact=exact, ci_low=low, ci_high=high, outside=outside,
                                          finite=repeats-outside, finite_covered=hits-outside,
                                          finite_conditional_coverage=(hits-outside)/(repeats-outside) if outside < repeats else ""))
    with (dest/"clusters.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=aggregate[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(aggregate)
    (dest/"cluster-witnesses.json").write_text(json.dumps(witnesses, indent=2)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    design = Path(__file__).parent/"data/cluster-design.json"
    run(json.loads(design.read_text()), args.out)
