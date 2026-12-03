"""Follow-up exact-sampler costs, separate from the registered float experiment."""
import argparse
import csv
import hashlib
import json
import math
import platform
import random
import statistics
import sys
import time
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

from sampler import CountedRandom, Sampler, retained_size

CASES = ((32, 2, 32), (128, 4, 1), (128, 4, 32), (256, 8, 32))
ARMS = (("whole", "exact"), ("whole", "exact-prefix"), ("window", "exact"),
        ("window", "exact-prefix"), ("dp", "exact"))
FIELDS = ("n", "k", "q", "batch", "block", "position", "seed", "method", "mode", "build_ns",
          "sample_ns", "bits", "attempts", "accepted", "overshoot", "weight_reject",
          "retained_bytes", "samples_sha256")


def plan():
    for n, k, b in CASES:
        q = Fraction(round(1000 * math.exp(-math.pi / math.sqrt(6*n))), 1000)
        for block in range(6):
            seed = 2315000 + 10000*n + b*10 + block
            order = list(ARMS)
            random.Random(seed + 91).shuffle(order)
            for pos, (method, mode) in enumerate(order):
                yield n, k, q, b, block, pos, seed, method, mode


def measure(output):
    with (output/"raw.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(FIELDS)
        for n, k, q, b, block, pos, seed, method, mode in plan():
            rng = CountedRandom(seed)
            start = time.process_time_ns()
            sampler = Sampler(n, k, q, method, mode)
            ready = time.process_time_ns()
            result = sampler.draw(rng, b)
            end = time.process_time_ns()
            assert all(sum(p) == n and p == sorted(p) for p in result["samples"])
            encoded = json.dumps(result["samples"], separators=(",", ":")).encode()
            writer.writerow([n, sampler.k, str(q), b, block, pos, seed, method, mode, ready-start,
                             end-ready, rng.bits, result["attempts"], b, result["rejected"]["overshoot"],
                             result["rejected"]["weight"], retained_size(sampler), hashlib.sha256(encoded).hexdigest()])
            f.flush()
    (output/"environment.json").write_text(json.dumps({"python":sys.version, "platform":platform.platform(),
           "clock":str(time.get_clock_info("process_time")), "samples_sha256":"SHA-256 of compact JSON lists"}, indent=2)+"\n")


def summarize(output, verify_samples=False):
    groups = defaultdict(dict)
    schedule = {(n, k if method == "window" else (n if method == "dp" else 0), b, block, method, mode):
                (str(q), pos, seed) for n, k, q, b, block, pos, seed, method, mode in plan()}
    with (output/"raw.csv").open() as f:
        for row in csv.DictReader(f):
            n,k,b,block,pos,seed = (int(row[x]) for x in ("n","k","batch","block","position","seed"))
            method, mode = row["method"], row["mode"]
            if schedule.pop((n,k,b,block,method,mode), None) != (row["q"], pos, seed):
                raise ValueError("unexpected exact design row")
            data = {key:int(row[key]) for key in FIELDS[9:-1]}
            if min(data.values()) < 0 or data["accepted"] != b or data["attempts"] != b + data["overshoot"] + data["weight_reject"]:
                raise ValueError("invalid exact counters")
            if verify_samples:
                rng = CountedRandom(seed)
                result = Sampler(n, k, Fraction(row["q"]), method, mode).draw(rng, b)
                encoded = json.dumps(result["samples"], separators=(",", ":")).encode()
                if (hashlib.sha256(encoded).hexdigest() != row["samples_sha256"] or
                    (rng.bits, result["attempts"], result["rejected"]["overshoot"], result["rejected"]["weight"]) !=
                    (data["bits"], data["attempts"], data["overshoot"], data["weight_reject"])):
                    raise ValueError("sample replay or random-work count differs")
            data["total_ns"] = data["build_ns"] + data["sample_ns"]
            groups[n,k,b,method,mode][block] = data
    if schedule:
        raise ValueError("incomplete exact matrix")
    with (output/"costs.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["n","k","batch","method","mode","median_build_ms","median_sample_ms","median_total_ms",
                         "median_bits_per_output","median_retained_bytes","observed_acceptance"])
        for key, values in sorted(groups.items()):
            def med(col):
                return statistics.median(v[col] for v in values.values())
            writer.writerow([*key, med("build_ns")/1e6, med("sample_ns")/1e6, med("total_ns")/1e6,
                             med("bits")/key[2], med("retained_bytes"), 6*key[2]/sum(v["attempts"] for v in values.values())])
    paired = []
    for n,k,b in CASES:
        for method, effective_k in (("whole",0), ("window",k)):
            old = groups[n,effective_k,b,method,"exact"]
            new = groups[n,effective_k,b,method,"exact-prefix"]
            ratios = [old[i]["bits"]/new[i]["bits"] for i in range(6)]
            changes = [(new[i]["total_ns"]-old[i]["total_ns"])/1e6 for i in range(6)]
            paired.append({"n":n,"k":effective_k,"batch":b,"method":method,
                           "bit_ratio_old_over_new_min_median_max":[min(ratios),statistics.median(ratios),max(ratios)],
                           "total_ms_new_minus_old_min_median_max":[min(changes),statistics.median(changes),max(changes)]})
    (output/"paired.json").write_text(json.dumps(paired, indent=2)+"\n")
    rows = sum(map(len, groups.values()))
    return {"rows":rows, "paired_comparisons":len(paired),
            "verified_sample_batches":rows if verify_samples else 0}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--analyze-only", action="store_true")
    p.add_argument("--verify-samples", action="store_true", help="regenerate all sample hashes and random-work counters")
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if not args.analyze_only:
        measure(args.output)
    print(json.dumps(summarize(args.output, args.verify_samples)))
