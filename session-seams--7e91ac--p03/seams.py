"""Offline session lab. All timestamps and widths are nonnegative integer seconds."""
import argparse
import csv
from collections import Counter, defaultdict
from dataclasses import dataclass
import math
from pathlib import Path
import random
import statistics
import sys
from tempfile import TemporaryDirectory

CONDITIONS = {
    "separated": (False, False),
    "slow_read": (True, False),
    "rapid_switch": (False, True),
    "both": (True, True),
}
WIDTHS = (900, 1800, 3600)
METHODS = ("gap", "clock")


@dataclass(frozen=True)
class Event:
    user: str
    event_id: str
    time: int


def generate(seed, slow, rapid):
    rng = random.Random(seed)
    streams = []
    for user in range(6):
        now = rng.randrange(3600)
        stream, labels = [], []
        for task in range(8):
            if task:
                short = rng.random() < .65
                between = rng.randint(2700, 5400)
                short_gap = rng.randint(30, 300)
                now += short_gap if rapid and short else between
            for step in range(rng.randint(3, 8)):
                if step:
                    long = rng.random() < .25
                    within = rng.randint(20, 240)
                    long_gap = rng.randint(1800, 2500)
                    now += long_gap if slow and long else within
                stream.append(Event(str(user), str(len(stream)), now))
                labels.append(task)
        streams.append((stream, labels))
    return streams


def partition(stream, method, width):
    if width <= 0 or method not in METHODS:
        raise ValueError("positive width and known method required")
    labels = []
    previous = None
    group = 0
    for row in stream:
        if previous and (row.time < previous.time or row.user != previous.user):
            raise ValueError("partition expects one user in timestamp order")
        if method == 'clock':
            group = row.time // width
        elif previous and row.time - previous.time >= width:
            group += 1
        labels.append(group)
        previous = row
    return labels


def pairs(counts):
    return sum(n * (n - 1) // 2 for n in counts.values())


def score(truth, predicted):
    if len(truth) != len(predicted):
        raise ValueError("label lengths differ")
    joint = pairs(Counter(zip(truth, predicted)))
    result = Counter({
        "same_pair_tp": joint,
        "split_pairs": pairs(Counter(truth)) - joint,
        "merge_pairs": pairs(Counter(predicted)) - joint,
        "true_cuts": 0, "true_joins": 0, "false_cuts": 0, "false_joins": 0,
    })
    for i in range(1, len(truth)):
        cut = truth[i-1] != truth[i]
        proposed = predicted[i-1] != predicted[i]
        result["true_cuts" if cut else "true_joins"] += 1
        result["false_cuts"] += proposed and not cut
        result["false_joins"] += cut and not proposed
    return result


def metrics(counts):
    twice_tp = 2 * counts["same_pair_tp"]
    denominator = twice_tp + counts["split_pairs"] + counts["merge_pairs"]
    return {
        "pair_f1": twice_tp / denominator if denominator else 1.0,
        "boundary_split_rate": counts["false_cuts"] / counts["true_joins"] if counts["true_joins"] else None,
        "boundary_merge_rate": counts["false_joins"] / counts["true_cuts"] if counts["true_cuts"] else None,
    }


def write_rows(path, rows, fields=None):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields or list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def percentile(values, p):
    i = p * (len(values) - 1)
    lower = math.floor(i)
    upper = math.ceil(i)
    return values[lower] + (i - lower) * (values[upper] - values[lower])


def interval(differences):
    rng = random.Random(49152)
    replicates = sorted(statistics.mean(rng.choices(differences, k=len(differences)))
                        for _ in range(2000))
    return percentile(replicates, .025), percentile(replicates, .975)


def experiment(directory):
    directory.mkdir(parents=True, exist_ok=True)
    events, scores, mistakes, summaries = [], [], [], []
    for condition, (slow, rapid) in CONDITIONS.items():
        grouped = defaultdict(list)
        for seed in range(24):
            streams = generate(seed, slow, rapid)
            for stream, truth in streams:
                for row, label in zip(stream, truth):
                    events.append(dict(condition=condition, seed=seed, user=row.user,
                                       event_id=row.event_id, time=row.time, intent=label))
            for width in WIDTHS:
                for method in METHODS:
                    total = Counter()
                    seen = set()
                    for stream, truth in streams:
                        prediction = partition(stream, method, width)
                        total.update(score(truth, prediction))
                        if seed == 0 and width == 1800:
                            for i in range(1, len(truth)):
                                cut = truth[i] != truth[i-1]
                                proposed = prediction[i] != prediction[i-1]
                                kind = "merge" if cut else "split"
                                if cut == proposed or kind in seen:
                                    continue
                                seen.add(kind)
                                mistakes.append(dict(condition=condition, seed=seed, method=method,
                                    width=width, error=kind, user=stream[i].user,
                                    id_before=stream[i-1].event_id, id_after=stream[i].event_id,
                                    t_before=stream[i-1].time, t_after=stream[i].time,
                                    true_before=truth[i-1], true_after=truth[i],
                                    pred_before=prediction[i-1], pred_after=prediction[i]))
                    rates = metrics(total)
                    scores.append(dict(condition=condition, seed=seed, width=width, method=method,
                                       **total, **rates))
                    grouped[width, method].append(rates)
        for width in WIDTHS:
            left, right = (grouped[width, method] for method in METHODS)
            deltas = [a["pair_f1"] - b["pair_f1"] for a, b in zip(left, right)]
            low, high = interval(deltas)
            summary = dict(condition=condition, width=width)
            for method in METHODS:
                for name in left[0]:
                    summary[method + "_" + name] = statistics.mean(
                        r[name] for r in grouped[width, method])
            summary.update(delta=statistics.mean(deltas), low=low, high=high)
            summaries.append(summary)
    write_rows(directory/"events.csv", events)
    write_rows(directory/"by_seed.csv", scores)
    write_rows(directory/"summary.csv", summaries)
    write_rows(directory/"errors.csv", mistakes)
    return summaries


def read_streams(filename):
    groups, keys = defaultdict(list), set()
    with filename.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if not {"user", "event_id", "time"} <= set(reader.fieldnames or []):
            raise ValueError("required CSV header: user,event_id,time")
        for number, record in enumerate(reader, start=2):
            try:
                user, eid, time = record["user"], record["event_id"], int(record["time"])
            except (ValueError, TypeError) as e:
                raise ValueError(f"row {number}: invalid integer time") from e
            if not user or not eid or time < 0 or (user, eid) in keys:
                raise ValueError(f"row {number}: missing ID, negative time or duplicate user/event")
            keys.add((user, eid))
            groups[user].append(Event(user, eid, time))
    return [sorted(stream, key=lambda e: e.time) for stream in groups.values()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="replay the fixed experiment")
    run.add_argument("--out", type=Path, required=True)
    replay = commands.add_parser("verify", help="regenerate and byte-compare four CSVs")
    replay.add_argument("directory", type=Path)
    infer = commands.add_parser("infer", help="partition one CSV of user,event_id,time")
    infer.add_argument("events", type=Path)
    infer.add_argument("--method", choices=METHODS, required=True)
    infer.add_argument("--width", type=int, default=1800)
    args = parser.parse_args()
    try:
        if args.command == "infer":
            if args.width <= 0:
                raise ValueError("width must be positive")
            streams = read_streams(args.events)
            writer = csv.writer(sys.stdout, lineterminator="\n")
            writer.writerow(["user","event_id","time","group"])
            for stream in streams:
                for event, group in zip(stream, partition(stream, args.method, args.width)):
                    writer.writerow([event.user, event.event_id, event.time, group])
        elif args.command == "run":
            result = experiment(args.out)
            for r in result:
                if r["width"] == 1800:
                    print(f'{r["condition"]:<15} delta {r["delta"]:+.4f} [{r["low"]:+.4f}, {r["high"]:+.4f}]')
        else:
            with TemporaryDirectory() as tmp:
                folder = Path(tmp)
                experiment(folder)
                for path in sorted(folder.iterdir()):
                    if path.read_bytes() != (args.directory/path.name).read_bytes():
                        raise ValueError(f"evidence differs: {path.name}")
                print("Verified all four experiment CSVs.")
    except (ValueError, OSError, csv.Error) as e:
        parser.exit(2, f"error: {e}\n")


if __name__ == "__main__":
    main()
