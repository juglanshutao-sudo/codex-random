"""Estimate a terminal median from two component moments, and test its errors."""
from itertools import product
from math import log
from statistics import median

import numpy as np
from scipy.special import gammaincinv

from model import component_arrays, components, response
from study import write_csv, write_json


def estimate(resistance_ohm, capacitance_pf):
    r, c = component_arrays(resistance_ohm, capacitance_pf)
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        # Normalizing each prefix/suffix contribution before taking products
        # avoids squaring large circuit time constants just to compute shape.
        prefix_r = np.cumsum(r)
        tail_c = np.cumsum(c[::-1])[::-1]
        elmore = float(r @ tail_c)
        if not np.isfinite(elmore) or elmore <= 0:
            raise ValueError("component scale is outside floating-point range")
        diagonal = (prefix_r * c) / elmore
        after = np.r_[tail_c[1:], 0.0]
        off_diagonal = (prefix_r * after) / elmore
        relative_variance = float(diagonal @ (diagonal + 2 * off_diagonal))
        shape = 1.0 / relative_variance
        estimate_ns = elmore * float(gammaincinv(shape, 0.5) / shape)
    return dict(elmore_ns=elmore, ln2_elmore_ns=log(2)*elmore,
                variance_over_mean_squared=relative_variance, gamma_shape=shape, gamma_t50_ns=estimate_ns)


def compare():
    rows = []
    settings = (
        ("registered", (1,2,4,8), (0.25,1,4), (0,1,5)),
        ("new_grid", (3,5,7), (0.5,2,3), (0.25,2)),
    )
    for group, sizes, tapers, loads in settings:
        for n, g, load in product(sizes, tapers, loads):
            r, c = components(n,g,load)
            predicted = estimate(r,c)
            full = response(r,c)
            crossing = full.crossing_ns(0.5)
            spectral = float(np.sum((1.0/full.rates)**2))
            rows.append(dict(group=group, stages=n, taper=g, load_pf=load, **predicted, t50_ns=crossing,
                             elmore_rel_error=predicted["elmore_ns"]/crossing-1,
                             ln2_elmore_rel_error=predicted["ln2_elmore_ns"]/crossing-1,
                             gamma_rel_error=predicted["gamma_t50_ns"]/crossing-1,
                             variance_rel_discrepancy=abs(predicted["variance_over_mean_squared"]/spectral-1)))
    return rows


def matched_cases():
    rows = []
    for n, g in ((1,1), (8,1), (8,4)):
        r,c = components(n,g,0)
        original_elmore = estimate(r,c)["elmore_ns"]
        scaled_r = r / original_elmore  # fix the first moment to 1 ns
        data = estimate(scaled_r,c)
        rows.append(dict(stages=n, taper=g, resistance_scale=1/original_elmore, **data,
                         actual_t50_ns=response(scaled_r,c).crossing_ns(0.5)))
    return rows


def run_moments(out):
    rows = compare()
    out.mkdir(parents=True, exist_ok=True)
    summaries = {}
    for group in ("registered","new_grid"):
        selected = [r for r in rows if r["group"] == group]
        stats = {}
        for predictor in ("elmore","ln2_elmore","gamma"):
            errors = [abs(r[predictor+"_rel_error"]) for r in selected]
            stats[predictor] = dict(median_abs_rel_error=median(errors), max_abs_rel_error=max(errors))
        # Treat roundoff-scale differences as ties, especially for N=1.
        deltas = [abs(r["gamma_rel_error"]) - abs(r["ln2_elmore_rel_error"]) for r in selected]
        summaries[group] = dict(rows=len(selected), predictors=stats,
                                gamma_more_accurate=sum(d < -1e-10 for d in deltas),
                                gamma_less_accurate=sum(d > 1e-10 for d in deltas),
                                tied=sum(abs(d) <= 1e-10 for d in deltas))
    discrepancy = max(r["variance_rel_discrepancy"] for r in rows)
    summaries["worst_variance_rel_discrepancy"] = discrepancy
    summaries["moment_identity_passed"] = discrepancy < 1e-8
    write_csv(out/"two_moments.csv",rows)
    write_csv(out/"matched_elmore.csv",matched_cases())
    write_json(out/"comparison.json",summaries)
    return summaries
