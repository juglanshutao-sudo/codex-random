"""Finite census and one-step certificates for the registered design."""
import argparse
from collections import Counter
import csv
import gzip
import io
import json
from math import gcd
from pathlib import Path
from tempfile import TemporaryDirectory

from house import hamilton, webster_path

HEADER = ("a", "b", "c", "h", "H_before", "H_after", "W_before", "W_after",
          "tie_before", "tie_after", "H_losers", "W_losers")
LABELS = "ABC"


def partitions():
    for total in range(8, 51):
        for a in range(1, total // 3 + 1):
            for b in range(a, (total - a) // 2 + 1):
                yield (a, b, total - a - b)


def losers(before, after):
    return "".join(name for name, x, y in zip(LABELS, before, after) if y < x)


def pack(values):
    return "/".join(map(str, values))


def evidence(weights, seats):
    history = webster_path(weights, seats + 1)
    stages = []
    for h in (seats, seats + 1):
        result, residues, tie = hamilton(weights, h)
        floors = [h * w // sum(weights) for w in weights]
        stages.append(dict(h=h, floors=floors, residues=residues, denominator=sum(weights),
                           surplus=h-sum(floors), tie=tie, Hamilton=result, Webster=history[h]))
    priorities = [f"{w}/{2*n+1}" for w, n in zip(weights, history[seats])]
    winners = [LABELS[next(i for i, (x,y) in enumerate(zip(old,new)) if y>x)]
               for old,new in zip(history,history[1:])]
    return dict(weights=weights, stages=stages,
                Hamilton_losers=losers(stages[0]["Hamilton"], stages[1]["Hamilton"]),
                Webster_priorities_at_h=priorities, Webster_round_winners=winners)


def record(counts, hloss, wloss, tie):
    counts["transitions"] += 1
    counts["Hamilton_losses"] += bool(hloss)
    counts["Webster_losses"] += bool(wloss)
    counts[tie + "_trials"] += 1
    counts[tie + "_losses"] += bool(hloss)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def run_census(destination):
    if destination.exists():
        raise ValueError(f"output directory already exists: {destination}")
    raw, ratios, by_seats = Counter(), Counter(), {}
    seen = set()
    first = {}
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as work:
        out = Path(work) / "run"
        out.mkdir()
        raw_file = out / "transitions.csv.gz"
        with raw_file.open("wb") as data, gzip.GzipFile(filename="", fileobj=data, mode="wb", mtime=0) as gz:
            with io.TextIOWrapper(gz, encoding="ascii", newline="") as stream:
                writer = csv.writer(stream, lineterminator="\n")
                writer.writerow(HEADER)
                for weights in partitions():
                    scale = gcd(*weights)
                    ratio = tuple(w // scale for w in weights)
                    count_ratio = ratio not in seen
                    seen.add(ratio)
                    path = webster_path(weights, 31)
                    old, _, tie0 = hamilton(weights, 3)
                    for h in range(3, 31):
                        new, _, tie1 = hamilton(weights, h+1)
                        hloss = losers(old, new)
                        wloss = losers(path[h], path[h+1])
                        tie = max((tie0, tie1), key=("strict","other","cutoff").index)
                        writer.writerow((*weights, h, pack(old), pack(new), pack(path[h]),
                                         pack(path[h+1]), tie0, tie1, hloss, wloss))
                        record(raw, hloss, wloss, tie)
                        record(by_seats.setdefault(h, Counter()), hloss, wloss, tie)
                        if count_ratio:
                            record(ratios, hloss, wloss, tie)
                        if hloss:
                            for key in ("any", tie):
                                if key not in first:
                                    first[key] = evidence(weights, h)
                        old, tie0 = new, tie1
        strict_exists = "strict" in first and sum(first["strict"]["weights"]) <= 25
        summary = dict(raw=raw, unique_ratios=ratios, by_initial_seats=by_seats,
                       H1=strict_exists and raw["Webster_losses"] == 0,
                       H2=bool(raw["Hamilton_losses"]) and 3*raw["strict_losses"] >= raw["Hamilton_losses"])
        write_json(out / "summary.json", summary)
        write_json(out / "first.json", first)
        out.rename(destination)
    return summary


def explain(cert):
    weights = cert["weights"]
    first, last = cert["stages"]
    print("组别             A       B       C")
    print("固定权重    ", " ".join(f"{w:7}" for w in weights))
    for stage in (first,last):
        print(f"\n总席 {stage['h']} · 追加席 {stage['surplus']} · 余数分母 {stage['denominator']}")
        for key, title in (("floors","整数商"), ("residues","余数"), ("Hamilton","Hamilton"), ("Webster","Webster")):
            print(f"{title:<10}", " ".join(f"{x:7}" for x in stage[key]))
        print("余数并列   ", {"cutoff":"跨过分配截线","other":"相等但不跨截线","strict":"无"}[stage["tie"]])
    print("\nHamilton 失席组", cert["Hamilton_losers"] or "无")
    print("Webster 下一席优先值", "  ".join(cert["Webster_priorities_at_h"]))
    print("Webster 逐席得主", " ".join(cert["Webster_round_winners"]))


def main():
    parser = argparse.ArgumentParser(description="增额失席：普查相邻总席数的精确分配")
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("case", help="并排核对两次分配")
    one.add_argument("weights", type=int, nargs=3, metavar="W")
    one.add_argument("seats", type=int, metavar="H")
    one.add_argument("--json", action="store_true")
    run = sub.add_parser("census", help="在新目录生成注册实验")
    run.add_argument("directory", type=Path)
    args = parser.parse_args()
    if args.command == "case":
        if min(args.weights) <= 0 or not 0 <= args.seats <= 10000:
            parser.error("权重须为正整数，H 的支持范围为 0 至 10000")
        cert = evidence(args.weights, args.seats)
        if args.json:
            print(json.dumps(cert, indent=2))
        else:
            explain(cert)
    else:
        try:
            counts = run_census(args.directory)["raw"]
        except (OSError, ValueError) as error:
            parser.error(str(error))
        print(f"{counts['transitions']} 次转移 · Hamilton {counts['Hamilton_losses']} 次失席"
              f" · Webster {counts['Webster_losses']} 次失席")


if __name__ == "__main__":
    main()
