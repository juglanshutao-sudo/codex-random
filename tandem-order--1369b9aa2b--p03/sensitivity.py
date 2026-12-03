"""Cross 96 common move streams with 16 shops, five scales and three budgets."""
import argparse
import csv
import gzip
import io
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

from experiment import LEVELS, SEEDS, instance
from tandem import Shop, exact, improve, starts

MOVE_SEEDS = range(96)
BUDGETS = (8, 24, 72)


def endpoint(run, budget):
    score = run["start_makespan"]
    for move in run["accepted_moves"]:
        if move["call"] > budget:
            break
        score = move["makespan"]
    return score


def measurements():
    for shop_seed in SEEDS:
        spec = instance(shop_seed)
        for scale in LEVELS:
            shop = Shop(spec, scale)
            optimum = exact(shop)["makespan"]
            orders = starts(shop)
            for move_seed in MOVE_SEEDS:
                runs = [improve(shop, orders[name], max(BUDGETS), move_seed)
                        for name in ("johnson", "family")]
                for budget in BUDGETS:
                    js, fs = (r["start_makespan"] for r in runs)
                    je, fe = (endpoint(r, budget) for r in runs)
                    yield {"shop_seed": shop_seed, "scale": scale, "move_seed": move_seed,
                           "calls_per_arm": budget, "opt": optimum, "j_start": js,
                           "f_start": fs, "j_end": je, "f_end": fe}


def breakdown(rows):
    # Include a positive gain for each arm's reduction in makespan.
    fields = {}
    for arm in ("j", "f"):
        for stage in ("start", "end"):
            fields[arm + "_" + stage + "_gap_pct"] = mean(
                100 * (r[arm + "_" + stage] - r["opt"]) / r["opt"] for r in rows)
        fields[arm + "_gain_pp"] = mean(
            100 * (r[arm + "_start"] - r[arm + "_end"]) / r["opt"] for r in rows)
    fields["delta_start_pp"] = fields["j_start_gap_pct"] - fields["f_start_gap_pct"]
    fields["delta_gain_pp"] = fields["j_gain_pp"] - fields["f_gain_pp"]
    fields["delta_end_pp"] = mean(100 * (r["j_end"] - r["f_end"]) / r["opt"] for r in rows)
    return fields


def grouped(rows, keys):
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[k] for k in keys)].append(row)
    return groups


def group_summary(rows, keys):
    return [dict(zip(keys, key), **breakdown(members))
            for key, members in sorted(grouped(rows, keys).items())]


def wtl(values):
    return {"johnson": sum(x < 0 for x in values), "tie": sum(x == 0 for x in values),
            "family": sum(x > 0 for x in values)}


def summarize(shops, streams):
    shop_groups = grouped(shops, ["scale", "calls_per_arm"])
    stream_groups = grouped(streams, ["scale", "calls_per_arm"])
    results = []
    for (level, budget), group in sorted(shop_groups.items()):
        by_stream = stream_groups[level, budget]
        result = {"scale": level, "calls_per_arm": budget, "shops": len(group),
                  "move_seeds": len(by_stream),
                  "shop_wins_after_averaging_streams": wtl([r["delta_end_pp"] for r in group]),
                  "stream_wins_after_averaging_shops": wtl([r["delta_end_pp"] for r in by_stream])}
        result.update({k: mean(r[k] for r in group) for k in group[0]
                       if k.endswith(("_pct", "_pp"))})
        results.append(result)
    return results


def write_csv(path, rows):
    with path.open("w", encoding="utf8", newline="") as f:
        csv_rows(f, rows)


def csv_rows(f, rows):
    writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


def run(out):
    rows = list(measurements())
    shops = group_summary(rows, ["scale", "calls_per_arm", "shop_seed"])
    streams = group_summary(rows, ["scale", "calls_per_arm", "move_seed"])
    out.mkdir(parents=True, exist_ok=True)
    with (out / "raw.csv.gz").open("wb") as f:
        with gzip.GzipFile(filename="", mode="wb", fileobj=f, mtime=0) as g:
            with io.TextIOWrapper(g, encoding="utf8", newline="") as text:
                csv_rows(text, rows)
    write_csv(out / "by-shop.csv", shops)
    write_csv(out / "by-move-seed.csv", streams)
    (out / "summary.json").write_text(json.dumps(summarize(shops, streams), indent=2) + "\n",
                                      encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
