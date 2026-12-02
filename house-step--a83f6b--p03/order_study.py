"""Hamilton counterfactuals under every fixed priority order of three groups."""
import argparse
from collections import Counter
import csv
import gzip
import io
from itertools import permutations
from pathlib import Path
from tempfile import TemporaryDirectory

from census import LABELS, losers, pack, partitions, write_json
from house import hamilton

ORDERS = tuple(permutations(range(3)))
NAMES = tuple("".join(LABELS[i] for i in order) for order in ORDERS)


def allocation(weights, seats, order):
    # Keep original labels after applying the selected tie-priority order.
    arranged = tuple(weights[i] for i in order)
    values, _, tie = hamilton(arranged, seats)
    by_label = [0, 0, 0]
    for index, value in zip(order, values):
        by_label[index] = value
    return tuple(by_label), tie


def compare(weights, seats):
    records = {}
    for name, order in zip(NAMES, ORDERS):
        old, _ = allocation(weights, seats, order)
        new, _ = allocation(weights, seats+1, order)
        records[name] = dict(before=old, after=new, losers=losers(old, new))
    return records


def gather(destination):
    if destination.exists():
        raise ValueError(f"output directory already exists: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    histogram, by_order, abc_status = Counter(), Counter(), Counter()
    strata = {key: Counter() for key in ("strict", "other", "cutoff")}
    examples = {}
    with TemporaryDirectory(dir=destination.parent) as scratch:
        working = Path(scratch)/"run"
        working.mkdir()
        with (working/"orders.csv.gz").open("wb") as raw, gzip.GzipFile(
                filename="", mode="wb", fileobj=raw, mtime=0) as compressed:
            with io.TextIOWrapper(compressed, encoding="ascii", newline="") as stream:
                writer = csv.writer(stream, lineterminator="\n")
                writer.writerow(("a","b","c","h","tie",*NAMES))
                for weights in partitions():
                    old = [allocation(weights, 3, order) for order in ORDERS]
                    for h in range(3,31):
                        new = [allocation(weights, h+1, order) for order in ORDERS]
                        outcomes = [losers(left[0],right[0]) for left,right in zip(old,new)]
                        involved = sum(bool(outcome) for outcome in outcomes)
                        tie = max((old[0][1],new[0][1]),key=("strict","other","cutoff").index)
                        writer.writerow((*weights,h,tie,*outcomes))
                        histogram[involved] += 1
                        strata[tie][involved] += 1
                        for name, outcome in zip(NAMES,outcomes):
                            by_order[name] += bool(outcome)
                        if involved == 6:
                            category = "always_" + tie
                        elif involved:
                            category = "depends_ABC_loses" if outcomes[0] else "depends_ABC_keeps"
                        else:
                            category = "never"
                        abc_status[category] += 1
                        if category not in examples and category != "never":
                            examples[category] = dict(weights=weights, h=h, orders=compare(weights,h))
                        old = new
        result = dict(transitions=sum(histogram.values()), per_order=by_order,
                      orders_with_loss={i:histogram[i] for i in range(7)},
                      tie_by_orders_with_loss={t:{i:c[i] for i in range(7)} for t,c in strata.items()},
                      ABC_sensitivity=abc_status)
        write_json(working/"summary.json", result)
        write_json(working/"examples.json", examples)
        working.rename(destination)
    return result


def main():
    parser = argparse.ArgumentParser(description="枚举全部六种固定平局顺序，保留群体身份")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("census", help="在新目录生成六顺序普查")
    run.add_argument("directory", type=Path)
    one = sub.add_parser("case", help="比较一个输入在六个顺序下的分配")
    one.add_argument("weights", type=int, nargs=3, metavar="W")
    one.add_argument("seats", type=int, metavar="H")
    args = parser.parse_args()
    if args.command == "census":
        try:
            result = gather(args.directory)
        except (OSError, ValueError) as error:
            parser.error(str(error))
        print(f"{result['transitions']} transitions × 6 orders")
        print("失席总数", dict(result["per_order"]))
    else:
        if min(args.weights) <= 0 or not 0 <= args.seats <= 10000:
            parser.error("权重须为正整数，H 的支持范围为 0 至 10000")
        print("组序     原分配       扩容后       失席组")
        for name,row in compare(args.weights,args.seats).items():
            print(f"{name:6}   {pack(row['before']):10}   {pack(row['after']):10}   {row['losers'] or '无'}")


if __name__ == "__main__":
    main()
