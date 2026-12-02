#!/usr/bin/env python3
"""Rank in-stock two-resistor dividers under DC voltage, current and per-SKU dissipation limits."""
import argparse
from collections import Counter
import csv
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from heapq import nsmallest
import json
import sys

from circuit import Metrics, Part, PowerPeak, evaluate, power_bounds
from inputs import read_design, read_stock


@dataclass(frozen=True)
class Pair:
    top: Part
    bottom: Part
    m: Metrics
    error_v: Fraction
    peaks: tuple[PowerPeak, PowerPeak]

    def power_excess(self):
        return max((peak.mw - part.max_mw for part, peak in zip((self.top, self.bottom), self.peaks)
                    if part.max_mw is not None), default=0)

    def rank(self):
        return self.error_v, self.m.peak_a, self.top.sku, self.bottom.sku


def describe(p, d):
    top, bottom, m = p.top, p.bottom, p.m
    rt, rb = top.band, bottom.band
    load = d.load
    load_ma = 0 if load.nom is None else 1000 * m.nom_v / load.nom
    bottom_ma = 1000 * m.nom_v / rb.nom

    nominal_power = dict(top_mw=(d.supply.nom - m.nom_v) * (bottom_ma + load_ma),
                         bottom_mw=m.nom_v * bottom_ma)

    def witness(vin, r1, r2, rl):
        return dict(vin_v=vin, top_ohm=r1, bottom_ohm=r2, load_ohm=rl)

    thermal = {}
    for position, part, peak in zip(("top", "bottom"), (top, bottom), p.peaks):
        margin = None if part.max_mw is None else part.max_mw - peak.mw
        thermal[position] = dict(peak_mw=peak.mw, max_mw=part.max_mw, headroom_mw=margin,
                                 witness=witness(d.supply.hi, peak.top, peak.bottom, peak.load))
    check = "unspecified" if top.max_mw is None else "within_ratings"
    if p.power_excess() > 0:
        check = "over_rating"

    return dict(top=top.sku, bottom=bottom.sku, top_ohm=rt.nom, bottom_ohm=rb.nom,
                low_v=m.low_v, high_v=m.high_v, nom_v=m.nom_v,
                open_nom_v=d.supply.nom * rb.nom / (rt.nom + rb.nom),
                worst_error_v=p.error_v, peak_source_ma=1000 * m.peak_a,
                nom_source_ma=bottom_ma + load_ma, nom_bottom_ma=bottom_ma, nom_load_ma=load_ma,
                nominal_power=nominal_power, power_rating_check=check, power=thermal,
                over_voltage_allowance_v=max(0, p.error_v - d.error),
                over_budget_ma=max(0, 1000 * m.peak_a - d.budget_ma),
                corners=dict(low_v=witness(d.supply.lo, rt.hi, rb.lo, load.lo),
                             high_v=witness(d.supply.hi, rt.lo, rb.hi, load.hi),
                             peak_source_ma=witness(d.supply.hi, rt.lo, rb.lo, load.lo)))


def optimize(design, stock, limit):
    counts = Counter(dict(assembled=0, feasible=0, voltage_only=0, current_only=0, both=0,
                          power_only=0, voltage_power=0, current_power=0, voltage_current_power=0))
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
                error = max(abs(v - design.target) for v in (m.low_v, m.high_v))
                p = Pair(top, bottom, m, error, power_bounds(design.supply, design.load, top, bottom))
                counts["assembled"] += 1
                bad_v = p.error_v > design.error
                bad_i = m.peak_a * 1000 > design.budget_ma
                excess = p.power_excess()
                if excess > 0:
                    group = {(False, False): "power_only", (True, False): "voltage_power",
                             (False, True): "current_power", (True, True): "voltage_current_power"}
                    counts[group[bad_v, bad_i]] += 1
                    if not (bad_v or bad_i):
                        remember("least_power_excess_within_voltage_current", (excess, p.rank()), p)
                    remember("smallest_voltage_error", p.rank(), p)
                    continue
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


def numeric(value):
    # Rare exponents outside the binary64 range still need a meaningful display.
    d = Decimal(value.numerator) / Decimal(value.denominator)
    f = float(d)
    return d if abs(f) == float("inf") or (f == 0 and d) else f


def json_numeric(value):
    n = numeric(value)
    return str(n) if isinstance(n, Decimal) else n


def short(pair):
    p = pair
    return (f"{p['top']} ({numeric(p['top_ohm']):.7g} Ω) → {p['bottom']} ({numeric(p['bottom_ohm']):.7g} Ω)"
            f"   {numeric(p['nom_v']):.7g} V   [{numeric(p['low_v']):.7g}, {numeric(p['high_v']):.7g}] V"
            f"   Δmax {numeric(p['worst_error_v']):.5g} V   peak {numeric(p['peak_source_ma']):.5g} mA")


def report_text(result):
    counts, limits = result["counts"], result["limits"]
    print(f"Target {numeric(limits['target_v']):.8g} ± {numeric(limits['max_error_v']):.8g} V"
          f"    source ≤ {numeric(limits['max_source_ma']):.8g} mA")
    print(f"{counts['feasible']}/{counts['assembled']} stock pairs feasible"
          f"    rejected: voltage {counts['voltage_only']}, current {counts['current_only']}, both {counts['both']}")
    thermal_groups = ("power_only", "voltage_power", "current_power", "voltage_current_power")
    if any(counts[k] for k in thermal_groups):
        print("Rejected with power exceedance: " + ", ".join(f"{k}={counts[k]}" for k in thermal_groups))
    if not counts["assembled"]:
        print("No ordered pair can be built with the listed quantities.")
    for index, p in enumerate(result["pairs"], 1):
        print(f"{index}. {short(p)}")
        print(f"   open {numeric(p['open_nom_v']):.7g} V    nominal source/bottom/load "
              + " / ".join(f"{numeric(p[key]):.6g}" for key in
                           ("nom_source_ma", "nom_bottom_ma", "nom_load_ma")) + " mA")
        power = p["nominal_power"]
        print(f"   nominal resistor power top/bottom {numeric(power['top_mw']):.6g} / "
              f"{numeric(power['bottom_mw']):.6g} mW")
        print_power(p)
    for reason, p in result["diagnostics"].items():
        print(f"{reason}: {short(p)}")
        print(f"   exceeds voltage allowance by {numeric(p['over_voltage_allowance_v']):.5g} V,"
              f" current budget by {numeric(p['over_budget_ma']):.5g} mA")
        print_power(p)


def print_power(p):
    values = []
    for key, val in p["power"].items():
        cap = "unspecified" if val["max_mw"] is None else f"{numeric(val['max_mw']):.6g}"
        values.append(f"{key} {numeric(val['peak_mw']):.6g}/{cap}")
    print("   peak/allowed mW: " + ", ".join(values) + f"    rating check: {p['power_rating_check']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("design", help="JSON design specification")
    parser.add_argument("inventory", help="CSV with sku,ohm,tol_pct,qty and optional max_mw")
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
        print(json.dumps(result, default=json_numeric, allow_nan=False, indent=2))
    else:
        report_text(result)
    return 0 if result["pairs"] else 1


if __name__ == "__main__":
    sys.exit(main())
