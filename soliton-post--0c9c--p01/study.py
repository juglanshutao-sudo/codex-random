"""Paired finite-budget trials. Outputs per-seed records and a compact table."""
import argparse
import csv
import gzip
import hashlib
import io
import math
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from fountain import MODES, encode, erasures, receive, split_data

FIELDS = ("k", "seed", "loss", "extra_pct", "mode", "sent", "received", "rank",
          "peeled", "initial_singletons", "status", "encoder_xors")
SIZES = (8, 24, 64)
LOSSES = (0., .1, .3)
EXTRA = (25, 50, 100)


def trials(count, decoder="peel"):
    for k in SIZES:
        max_n = k * 2
        for seed in range(count):
            data = random.Random(f"letter/{k}/{seed}").randbytes(7 * k - 3)
            width, parts = split_data(data, k)
            digest = hashlib.sha256(data).hexdigest()
            traces = {}
            for loss in LOSSES:
                channel = erasures(seed, loss)
                traces[loss] = [not next(channel) for _ in range(max_n)]
            for mode in MODES:
                packets = [encode(parts, mode, seed, i) for i in range(max_n)]
                for extra in EXTRA:
                    sent = math.ceil(k * (100 + extra) / 100)
                    xors = sum(m.bit_count()-1 for m, _ in packets[:sent])
                    for loss, good in traces.items():
                        arrived = [row for row, ok in zip(packets[:sent], good) if ok]
                        report, decoded = receive(arrived, k, width, len(data), digest, decoder)
                        if decoded is not None and decoded != data:
                            raise AssertionError("byte-for-byte comparison failed")
                        if decoder == "hybrid":
                            report["recovered_sha256"] = hashlib.sha256(decoded).hexdigest() if decoded is not None else ""
                        yield dict(k=k, seed=seed, loss=loss, extra_pct=extra, mode=mode,
                                   sent=sent, encoder_xors=xors, **report)


def mcnemar(b, c):
    n = b + c
    return min(1., 2 * sum(math.comb(n, i) for i in range(min(b,c)+1)) / 2**n)


def run(out, count):
    out.mkdir(parents=True, exist_ok=True)
    grouped = defaultdict(dict)
    with (out / "trials.csv.gz").open("wb") as raw:
        with gzip.GzipFile(fileobj=raw, mode="wb", filename="", mtime=0) as zipfile:
            with io.TextIOWrapper(zipfile, encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=FIELDS)
                writer.writeheader()
                for row in trials(count):
                    writer.writerow(row)
                    group = (row["k"], row["loss"], row["extra_pct"], row["mode"])
                    grouped[group][row["seed"]] = row
    with (out / "summary.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["k","loss","extra_pct","mode","trials","success","too_few",
                    "rank_deficient","peel_stall","mean_received","mean_encoder_xors"])
        for key, rows in sorted(grouped.items()):
            outcomes = Counter(r["status"] for r in rows.values())
            w.writerow([*key, count, *(outcomes[s] for s in
                         ("verified","too_few","rank_deficient","peel_stall")),
                         round(mean(r["received"] for r in rows.values()), 3),
                         round(mean(r["encoder_xors"] for r in rows.values()), 3)])
    robust = grouped[64,.1,100,"robust"]
    ideal = grouped[64,.1,100,"ideal"]
    b = sum(robust[i]["status"] == "verified" and ideal[i]["status"] != "verified"
            for i in robust)
    c = sum(ideal[i]["status"] == "verified" and robust[i]["status"] != "verified"
            for i in ideal)
    print(f"trials={len(grouped)*count} cells={len(grouped)} seeds_per_cell={count}")
    print(f"H1 k=64 loss=0.1 extra_pct=100 robust_only={b} ideal_only={c}"
          f" paired_delta={(b-c)/count:.5f} exact_two_sided_p={mcnemar(b,c):.6g}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--trials", type=int, default=96)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if not 1 <= a.trials <= 512:
        p.error("use 1..512 paired trials")
    run(a.out, a.trials)
