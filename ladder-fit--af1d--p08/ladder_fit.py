#!/usr/bin/env python3
"""Rank in-stock two-resistor dividers under DC voltage and source-current limits."""
import argparse
from collections import Counter
import csv
from dataclasses import dataclass
from fractions import Fraction
from heapq import nsmallest
import json
import sys

from circuit import Metrics, Part, evaluate
from inputs import read_design, read_stock


@dataclass(frozen=True)
class Pair:
    top: Part
    bottom: Part
    m: Metrics
    error_v: Fraction

    def rank(self):
        return self.error_v, self.m.peak_a, self.top.sku, self.bottom.sku


def describe(p, d):
    top, bottom, m = p.top, p.bottom, p.m
    rt, rb = top.band, bottom.band
    load = d.load
    load_ma = 0 if load.nom is None else 1000 * m.nom_v / load.nom
    bottom_ma = 1000 * m.nom_v / rb.nom

    def witness(vin, r1, r2, rl):
        return dict(vin_v=vin, top_ohm=r1, bottom_ohm=r2, load_ohm=rl)

    return dict(top=top.sku, bottom=bottom.sku, top_ohm=rt.nom, bottom_ohm=rb.nom,
                low_v=m.low_v, high_v=m.high_v, nom_v=m.nom_v,
                open_nom_v=d.supply.nom * rb.nom / (rt.nom + rb.nom),
                worst_error_v=p.error_v, peak_source_ma=1000 * m.peak_a,
                nom_source_ma=bottom_ma + load_ma, nom_bottom_ma=bottom_ma, nom_load_ma=load_ma,
                over_voltage_allowance_v=max(0, p.error_v - d.error),
                over_budget_ma=max(0, 1000 * m.peak_a - d.budget_ma),
                corners=dict(low_v=witness(d.supply.lo, rt.hi, rb.lo, load.lo),
                             high_v=witness(d.supply.hi, rt.lo, rb.hi, load.hi),
                             peak_source_ma=witness(d.supply.hi, rt.lo, rb.lo, load.lo)))


def optimize(design, stock, limit):
    counts = Counter(dict(assembled=0, feasible=0, voltage_only=0, current_only=0, both=0))
    best = {}
    available = [part for part in stock if part.qty > 0]

    def remember(name, key, pair):
        if name not in best or key < best[name][0]:
            best[name] = (key, pair)

    def candidates():
        for top in available:
            for bottom in available:
                if top is bottom and top.qty < 2:
                    continue
                m = evaluate(design.supply, design.load, top, bottom)
                p = Pair(top, bottom, m, max(abs(v - design.target) for v in (m.low_v, m.high_v)))
                counts["assembled"] += 1
                bad_v = p.error_v > design.error
                bad_i = m.peak_a * 1000 > design.budget_ma
                if not (bad_v or bad_i):
                    counts["feasible"] += 1
                    yield p
                    continue
                if bad_v and bad_i:
                    counts["both"] += 1
                elif bad_i:
                    counts["current_only"] += 1
                    remember("lowest_current_within_voltage", (m.peak_a, p.rank()), p)
                else:
                    counts["voltage_only"] += 1
                    remember("best_voltage_within_current", p.rank(), p)
                remember("smallest_voltage_error", p.rank(), p)

    winners = nsmallest(limit, candidates(), key=Pair.rank)
    diagnostics = {} if winners else {name: describe(p, design) for name, (_, p) in best.items()}
    return dict(status="feasible" if winners else "infeasible", counts=dict(counts),
                limits=dict(target_v=design.target, max_error_v=design.error,
                            max_source_ma=design.budget_ma),
                pairs=[describe(p, design) for p in winners], diagnostics=diagnostics)


def short(pair):
    p = pair
    return (f"{p['top']} ({float(p['top_ohm']):.7g} Ω) → {p['bottom']} ({float(p['bottom_ohm']):.7g} Ω)"
            f"   {float(p['nom_v']):.7g} V   [{float(p['low_v']):.7g}, {float(p['high_v']):.7g}] V"
            f"   Δmax {float(p['worst_error_v']):.5g} V   peak {float(p['peak_source_ma']):.5g} mA")


def report_text(result):
    counts, limits = result["counts"], result["limits"]
    print(f"Target {float(limits['target_v']):.8g} ± {float(limits['max_error_v']):.8g} V"
          f"    source ≤ {float(limits['max_source_ma']):.8g} mA")
    print(f"{counts['feasible']}/{counts['assembled']} stock pairs feasible"
          f"    rejected: voltage {counts['voltage_only']}, current {counts['current_only']}, both {counts['both']}")
    if not counts["assembled"]:
        print("No ordered pair can be built with the listed quantities.")
    for index, p in enumerate(result["pairs"], 1):
        print(f"{index}. {short(p)}")
        print(f"   open {float(p['open_nom_v']):.7g} V    nominal source/bottom/load "
              + " / ".join(f"{float(p[key]):.6g}" for key in
                           ("nom_source_ma", "nom_bottom_ma", "nom_load_ma")) + " mA")
    for reason, p in result["diagnostics"].items():
        print(f"{reason}: {short(p)}")
        print(f"   exceeds voltage allowance by {float(p['over_voltage_allowance_v']):.5g} V,"
              f" current budget by {float(p['over_budget_ma']):.5g} mA")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("design", help="JSON design specification")
    parser.add_argument("inventory", help="CSV with sku,ohm,tol_pct,qty")
    parser.add_argument("--limit", type=int, default=5, help="maximum feasible pairs shown (default 5)")
    parser.add_argument("--json", action="store_true", help="structured report including corner witnesses")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")
    try:
        result = optimize(read_design(args.design), read_stock(args.inventory), args.limit)
    except (ValueError, OSError, csv.Error) as error:
        parser.exit(2, f"ladder-fit: {error}\n")
    if args.json:
        print(json.dumps(result, default=float, allow_nan=False, indent=2))
    else:
        report_text(result)
    return 0 if result["pairs"] else 1


if __name__ == "__main__":
    sys.exit(main())
