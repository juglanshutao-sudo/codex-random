"""Paired AWGN trial and reproducible data export. Uses the Python standard library."""
import argparse
import csv
import json
import math
import random
from pathlib import Path

from codec import decode, encode

DB = (0, 2, 4)
SEEDS = tuple(range(41, 49))
FRAMES = 256
PAYLOAD = 24
RATE = PAYLOAD / (2 * (PAYLOAD + 2))


def simulate(db, seed, frame):
    # Separate, directly addressable frame streams for replay.
    rng = random.Random(f"trellis-margin-v1/{db}/{seed}/{frame}")
    message = tuple(rng.getrandbits(1) for _ in range(PAYLOAD))
    coded = encode(message)
    sigma = (2 * RATE * 10 ** (db / 10)) ** -0.5
    received = tuple(1 - 2 * bit + rng.gauss(0, sigma) for bit in coded)
    return {
        "db": db, "seed": seed, "frame": frame, "sigma": sigma,
        "message": message, "coded": coded, "rx": received,
        "hard": decode(received, "hard"), "soft": decode(received, "soft"),
    }


def error_count(sent, decision):
    return sum(x != y for x, y in zip(sent, decision, strict=True))


def exact_p(hard_only, soft_only):
    # Under H0 discordant frame outcomes are equiprobable. Sum exact integers.
    total = hard_only + soft_only
    return sum(math.comb(total, k) for k in range(hard_only, total + 1)) / (1 << total)


def summarize(rows):
    count = len(rows)
    hard = [row["hard_errors"] for row in rows]
    soft = [row["soft_errors"] for row in rows]
    hard_only = sum(h > 0 and s == 0 for h, s in zip(hard, soft))
    soft_only = sum(s > 0 and h == 0 for h, s in zip(hard, soft))
    both_fail = sum(s > 0 and h > 0 for h, s in zip(hard, soft))
    p = exact_p(hard_only, soft_only)
    return dict(frames=count, both_pass=count - both_fail - hard_only - soft_only,
                both_fail=both_fail, hard_only=hard_only, soft_only=soft_only,
                hard_fer=(both_fail + hard_only) / count, soft_fer=(both_fail + soft_only) / count,
                hard_ber=sum(hard) / (count * PAYLOAD), soft_ber=sum(soft) / (count * PAYLOAD),
                fer_difference=(hard_only - soft_only) / count, p_one_sided=p,
                supported=hard_only > soft_only and p < 0.05 / len(DB))


def export_csv(path, records):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=records[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    rows, by_seed, summary = [], [], []
    for db in DB:
        condition = []
        for seed in SEEDS:
            group = []
            for frame in range(FRAMES):
                trial = simulate(db, seed, frame)
                group.append(dict(db=db, seed=seed, frame=frame,
                                  hard_errors=error_count(trial["message"], trial["hard"]),
                                  soft_errors=error_count(trial["message"], trial["soft"])))
            by_seed.append(dict(db=db, seed=seed, **summarize(group)))
            condition.extend(group)
        summary.append(dict(db=db, **summarize(condition)))
        rows.extend(condition)
    export_csv(out / "frames.csv", rows)
    export_csv(out / "seeds.csv", by_seed)
    export_csv(out / "summary.csv", summary)
    print(json.dumps(summary, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    sim = commands.add_parser("run", help="run all fixed, preregistered conditions")
    sim.add_argument("--out", type=Path, required=True)
    rep = commands.add_parser("replay", help="inspect one frame with both decisions")
    rep.add_argument("db", choices=DB, type=int)
    rep.add_argument("seed", choices=SEEDS, type=int)
    rep.add_argument("frame", choices=range(FRAMES), metavar="FRAME_0_TO_255", type=int)
    args = parser.parse_args()
    if args.command == "run":
        run(args.out)
    else:
        print(json.dumps(simulate(args.db, args.seed, args.frame), indent=2))


if __name__ == "__main__":
    main()
