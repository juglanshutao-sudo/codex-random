"""Exact finite-horizon cost-gap polynomial conditional on the number of copies."""
import csv
import json
from collections import defaultdict
from fractions import Fraction as F
from math import comb

from model import advance


def conditional_costs(weights, initial, steps, rule):
    """Accumulate integer mass and total comparisons for each copy count and state."""
    total_weight = sum(weights)
    positive = [(symbol, weight) for symbol, weight in enumerate(weights) if weight]
    layer = {}
    transitions = {}
    for symbol, weight in positive:
        order, cost = advance(initial, symbol, rule)
        layer[0, order, symbol] = (weight, cost * weight)
    for _ in range(1, steps):
        following = defaultdict(lambda: [0, 0])
        for (copies, order, previous), (mass, rewards) in layer.items():
            state = order, previous
            if state not in transitions:
                edges = []
                # A redraw can pick the previous symbol. It still counts as a redraw.
                branches = [(0, symbol, w) for symbol, w in positive] + [(1, previous, total_weight)]
                for increment, symbol, multiplicity in branches:
                    new_order, cost = advance(order, symbol, rule)
                    edges.append((increment, new_order, symbol, multiplicity, cost))
                transitions[state] = edges
            for increment, new_order, symbol, multiplicity, cost in transitions[state]:
                entry = following[copies+increment, new_order, symbol]
                entry[0] += mass * multiplicity
                entry[1] += (rewards + mass * cost) * multiplicity
        layer = following
    mass_by_count = [0] * steps
    cost_by_count = [0] * steps
    for (copies, _, _), (mass, rewards) in layer.items():
        mass_by_count[copies] += mass
        cost_by_count[copies] += rewards
    unit = total_weight**steps
    coefficients = []
    for k, (mass, rewards) in enumerate(zip(mass_by_count, cost_by_count)):
        if mass != unit * comb(steps-1, k):
            raise ArithmeticError("conditional mass check failed")
        coefficients.append(F(rewards, mass*steps))
    return coefficients


def evaluate(coefficients, rho):
    degree = len(coefficients) - 1
    return sum(comb(degree,k)*value*rho**k*(1-rho)**(degree-k)
               for k,value in enumerate(coefficients))


def root_certificate(coefficients, refinements):
    signs = [(x>0)-(x<0) for x in coefficients if x]
    variations = sum(a != b for a,b in zip(signs,signs[1:]))
    result = {
        "basis_order":len(coefficients)-1, "zero_at_0":not coefficients[0],
        "zero_at_1":not coefficients[-1], "sign_variations_ignoring_zeros":variations,
        "interval":"open (0,1); root counts include multiplicity",
    }
    if not signs:
        return {**result,"status":"identically_zero","interior_count":"infinite"}
    if variations > 1:
        return {**result,"status":"upper_bound","interior_count":None,
                "interior_count_upper":variations,"interior_count_parity":variations%2}
    result.update(status="exact_count", interior_count=variations)
    if variations == 1:
        lo, hi = F(0), F(1)
        # First/last nonzero coefficient gives the one-sided sign even at endpoint zeros.
        for _ in range(refinements):
            mid = (lo+hi)/2
            value = evaluate(coefficients, mid)
            if not value:
                lo = hi = mid
                break
            if (value > 0) == (signs[0] > 0):
                lo = mid
            else:
                hi = mid
        result["unique_interior_bracket"] = {
            "lo":str(lo),"hi":str(hi),"lo_gap":str(evaluate(coefficients,lo)),
            "hi_gap":str(evaluate(coefficients,hi))}
    return result


def write_certificate(weights, initial, steps, refinements, out):
    mtf = conditional_costs(weights, initial, steps, "mtf")
    transpose = conditional_costs(weights, initial, steps, "transpose")
    gaps = [a-b for a,b in zip(mtf, transpose)]
    with (out/"bernstein.csv").open("w",newline="") as stream:
        rows = csv.writer(stream)
        rows.writerow(["copy_count","conditional_mtf","conditional_transpose","gap","sign"])
        for k,(a,b,gap) in enumerate(zip(mtf,transpose,gaps)):
            rows.writerow([k,a,b,gap,(gap>0)-(gap<0)])
    result = root_certificate(gaps, refinements)
    (out/"certificate.json").write_text(json.dumps(result,indent=2)+"\n")
    return result
