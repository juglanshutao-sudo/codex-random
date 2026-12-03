"""Fit aggregated availability logs, solve an ordering problem, or repeat the experiment."""
import argparse
import csv
import hashlib
import json
import math
import random
import statistics
from pathlib import Path

from diagnostics import diagnose
from service_cost import fee_value, order_at, order_lines
from model import Shelf, check_probs, draw, fit, naive, optimal, pair, positive_int, replay, sale, validate_log

ROOT = Path(__file__).resolve().parent
DEFAULT = ROOT / "design.json"
FIELDS = ["state", "slots", "sold_A", "sold_B"]


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path):
    counts = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            raise ValueError(f"expected CSV header {','.join(FIELDS)}")
        for i, row in enumerate(reader, 2):
            state = row["state"]
            if None in row or None in row.values():
                raise ValueError(f"invalid columns on row {i}")
            values = [int(row[k]) for k in FIELDS[1:]]
            # Validate individual rows even if aggregation could mask a negative count.
            if values != [0,0,0]:
                validate_log({state:values})
            elif state not in {"AB","A","B","-"}:
                raise ValueError(f"invalid state on row {i}")
            total = counts.setdefault(state, [0,0,0])
            for k, value in enumerate(values):
                total[k] += value
    return counts


def read_design(path):
    design = json.loads(path.read_text(encoding="utf8"))
    shelf = Shelf.read(design["shelf"])
    positive_int(design["seed"], "seed", 0, 2**63-1)
    positive_int(design["replicates"], "replicates", 2, 10000)
    positive_int(design["train_slots"], "train_slots", 1, 1000000)
    positive_int(design["test_days"], "test_days", 1, 100000)
    if not isinstance(design["regimes"], list) or not design["regimes"]:
        raise ValueError("supply at least one regime")
    names = set()
    for reg in design["regimes"]:
        name = reg["name"]
        if not isinstance(name, str) or not name or name in names:
            raise ValueError("regime names must be unique nonempty strings")
        names.add(name)
        check_probs(reg["prob"])
        e = reg["exposure"]
        if (not isinstance(e, list) or len(e) != 3 or
            not all(type(x) in (float,int) and math.isfinite(x) and 0 <= x <= 1 for x in e)
            or abs(sum(e)-1) > 1e-10):
            raise ValueError("exposure must contain three nonnegative weights summing to one")
        for state, override in reg.get("training_primary_by_state", {}).items():
            if state not in {"AB","A","B"} or sum(pair(override, "override")) > 1:
                raise ValueError("invalid primary-demand override")
    return design, shelf


def train(reg, size, rng):
    counts = {s:[0,0,0] for s in ("AB","A","B")}
    primary = [0,0]
    willing = [0,0]
    ab, a_only, _ = reg["exposure"]
    by_state = {}
    for state in counts:
        ab_prob = reg.get("training_primary_by_state", {}).get(state, reg["prob"][:2])
        by_state[state] = (*ab_prob, *reg["prob"][2:])
    for _ in range(size):
        coin = rng.random()
        state = "AB" if coin < ab else ("A" if coin < ab+a_only else "B")
        first, switch = draw(rng, by_state[state])
        bought = sale(first, switch, "A" in state, "B" in state)
        counts[state][0] += 1
        if bought >= 0:
            counts[state][1+bought] += 1
        if first >= 0:
            primary[first] += 1
            willing[first] += int(switch)
    return counts, primary, willing


def bootstrap(values, rng):
    if not values:
        return None, None, None
    mean = statistics.fmean(values)
    if len(values) == 1:
        return mean, None, None
    samples = sorted(statistics.fmean(rng.choices(values, k=len(values))) for _ in range(2000))
    return mean, samples[49], samples[1949]


def summary(rows, seed):
    output = []
    for reg in dict.fromkeys(x["regime"] for x in rows):
        subset = [r for r in rows if r["regime"] == reg]
        base = {r["rep"]:r for r in subset if r["method"] == "naive"}
        for method in ("naive","both_no_switch","exposure","full","oracle"):
            matched = [r for r in subset if r["method"] == method]
            row = dict(regime=reg, method=method, available=len(matched), total=len(base))
            for key in ("cost","fill","first_fill"):
                values = [r[key] for r in matched if r[key] is not None]
                row[key] = statistics.fmean(values) if values else None
            delta = [base[r["rep"]]["cost"]-r["cost"] for r in matched]
            row["saving"],row["lo95"],row["hi95"] = bootstrap(
                delta, random.Random(f"{seed}|{reg}|{method}|bootstrap"))
            output.append(row)
    return output


def run(path, directory):
    design, shelf = read_design(path)
    directory.mkdir(parents=True, exist_ok=True)
    logs, results, estimates = [], [], []
    for reg in design["regimes"]:
        name, truth = reg["name"], reg["prob"]
        oracle = optimal(truth, shelf)[0]
        for rep in range(design["replicates"]):
            key = f"{design['seed']}|{name}|{rep}|"
            counts, primary, willing = train(reg, design["train_slots"], random.Random(key+"train"))
            for state, (n,a,b) in counts.items():
                logs.append(dict(regime=name, rep=rep, state=state, slots=n, sold_A=a, sold_B=b))
            f = fit(counts)
            estimates.append(dict(regime=name, rep=rep, p_A=f["p_A"], p_B=f["p_B"],
                                  raw_A_to_B=f["raw"][0], raw_B_to_A=f["raw"][1],
                                  A_to_B=f["switch"][0], B_to_A=f["switch"][1],
                                  issues=" | ".join(f["issues"]),
                                  primary_A=primary[0], primary_B=primary[1],
                                  willing_A=willing[0], willing_B=willing[1]))
            models = {"naive":naive(counts)}
            if f["p_A"] is not None:
                models["both_no_switch"] = (f["p_A"],f["p_B"],0,0)
            if f["identified"]:
                models["exposure"] = (f["p_A"],f["p_B"],*f["switch"])
            models["full"] = (*[n/design["train_slots"] for n in primary],
                              *[w/n if n else 0 for w,n in zip(willing,primary)])
            allocations = {k:optimal(p, shelf)[0] for k,p in models.items()}
            allocations["oracle"] = oracle
            rng = random.Random(key+"holdout")
            days = [[draw(rng, truth) for _ in range(shelf.slots)] for _ in range(design["test_days"])]
            scored = {stock:replay(days, stock, shelf) for stock in set(allocations.values())}
            for method, (x,y) in allocations.items():
                results.append(dict(regime=name, rep=rep, method=method, stock_A=x, stock_B=y,
                                    **scored[x,y]))
    for filename, data in [("logs.csv",logs),("estimates.csv",estimates),
                           ("replicates.csv",results),("summary.csv",summary(results,design["seed"]))]:
        write_csv(directory/filename, data)
    return dict(output=str(directory), design_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                independent_pairs=len(design["regimes"])*design["replicates"],
                comparisons=len(results))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    fp = sub.add_parser("fit", help="infer from availability logs and solve order")
    fp.add_argument("log", type=Path)
    fp.add_argument("--switch-cost",type=float,default=0.0,help="cost for each accepted substitution")
    fp.add_argument("--design", type=Path, default=DEFAULT)
    ep = sub.add_parser("experiment", help="generate replicate data and paired comparisons")
    ep.add_argument("--design", type=Path, default=DEFAULT)
    ep.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "fit":
            shelf = Shelf.read(json.loads(args.design.read_text())["shelf"])
            fee = fee_value(args.switch_cost)
            counts = read_csv(args.log)
            data = fit(counts)
            data["support"] = diagnose(counts, data)
            probs = (data["p_A"],data["p_B"],*data["switch"])
            if data["identified"]:
                lines = order_lines(probs,shelf)
                stock = order_at(lines,fee)
                base,swaps = lines[stock]
                data.update(order=stock,predicted_daily_cost=base+fee*swaps,switch_cost=fee,
                            expected_substitutions_per_day=swaps,zero_fee_order=order_at(lines,0))
            data["naive_order"], data["naive_predicted_daily_cost"] = optimal(naive(counts),shelf)
        else:
            data = run(args.design,args.out)
        print(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False))
    except (OSError, TypeError, ValueError, KeyError, csv.Error) as e:
        parser.exit(2, f"error: {e}\n")


if __name__ == "__main__":
    main()
