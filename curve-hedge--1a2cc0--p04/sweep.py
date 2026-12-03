"""Run every registered case, including unsolved positions, and emit raw observations."""
import argparse
import csv
import json
from pathlib import Path

from curve_hedge import SHAPES, STRATEGIES, run

HERE = Path(__file__).resolve().parent
MENUS = {"covered": [1, 3, 6, 9, 12], "short_tail": [2, 3.3, 5.8, 7.2, 9],
         "outside_keys": [0.5, 3, 6, 9, 14], "replica": [1.6, 4, 8, 11], "rank_limited": [1, 3]}
CURVES = {"flat": [[1, 0.03], [5, 0.03], [12, 0.03]],
          "rising": [[1, 0.015], [5, 0.03], [12, 0.045]]}
FIELDS = ("curve", "menu", "strategy", "status", "shape", "shock_bp", "asset_pv", "liability_pv",
          "surplus", "surplus_pvbp", "linear_pvbp", "remainder_pvbp")


def cases():
    template = json.loads((HERE/"examples/covered.json").read_text())
    for curve, rates in CURVES.items():
        for menu, terms in MENUS.items():
            yield curve, menu, dict(template, assets_years=terms, base_curve=rates)


def export(raw, positions):
    records = []
    writer = csv.DictWriter(raw, FIELDS, lineterminator="\n")
    writer.writeheader()
    positions_doc = {}
    for curve, menu, doc in cases():
        result = run(doc)
        positions_doc[f"{curve}/{menu}"] = dict(input=doc, liability_pv0=result["liability_pv0"],
                                                positions=result["positions"])
        found = {(r["strategy"],r["shape"],r["shock_bp"]):r for r in result["observations"]}
        for strategy in STRATEGIES:
            status = result["positions"][strategy]["status"]
            for shape in SHAPES:
                for bp in doc["shock_bp"]:
                    r = dict(curve=curve, menu=menu, strategy=strategy, status=status, shape=shape, shock_bp=bp)
                    r.update(found.get((strategy,shape,bp), {}))
                    records.append(r)
                    writer.writerow(r)
    json.dump(positions_doc, positions, indent=2, allow_nan=False)
    positions.write("\n")
    return records


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path, help="directory for grid.csv and positions.json")
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output/"grid.csv").open("w", newline="", encoding="utf8") as grid, (
            args.output/"positions.json").open("w", encoding="utf8") as positions:
        rows = export(grid, positions)
    print(f"{len(rows)} registered observations; {sum(r['status']=='matched' for r in rows)} priced; "
          f"{sum(r['status']!='matched' for r in rows)} marked unavailable")
