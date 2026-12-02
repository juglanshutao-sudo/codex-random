"""Two independent descriptions of a single-pass, steady, sensible-heat exchanger."""
from dataclasses import dataclass
import csv
import math

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

from lmtd import logmean


@dataclass(frozen=True)
class Case:
    flow: str
    hot_in: float
    cold_in: float
    ch: float   # Capacity rates in W/K
    cc: float
    segments: tuple  # (area in m², local overall U in W/m²/K), along hot flow

    @property
    def ua(self):
        return math.fsum(a*u for a, u in self.segments)

    def validate(self):
        if self.flow not in ("parallel", "counter"):
            raise ValueError("Flow must be parallel or counter.")
        if not (-273.15 <= self.cold_in <= self.hot_in <= 2000):
            raise ValueError("Require -273.15 <= cold inlet <= hot inlet <= 2000 Celsius.")
        if not all(1e-3 <= c <= 1e9 for c in (self.ch, self.cc)):
            raise ValueError("Capacity rates must lie in [0.001, 1e9] W/K.")
        if not 1 <= len(self.segments) <= 256:
            raise ValueError("Specify 1 to 256 segments.")
        if not all(1e-9 <= a <= 1e9 and math.isfinite(u) and u >= 0
                   for a, u in self.segments):
            raise ValueError("Each area must lie in [1e-9, 1e9] m² and U must be finite and nonnegative.")
        if self.ua / min(self.ch, self.cc) > 100:
            raise ValueError("NTU must be <= 100 in this teaching experiment.")


def read_segments(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = csv.DictReader(f)
        if rows.fieldnames != ["area_m2", "U_W_m2K"]:
            raise ValueError("Segment header must be area_m2,U_W_m2K.")
        result = []
        for line, row in enumerate(rows, start=2):
            try:
                if None in row:
                    raise ValueError("extra column")
                result.append((float(row["area_m2"]), float(row["U_W_m2K"])))
            except (ValueError, TypeError) as exc:
                raise ValueError(f"Invalid segment at CSV line {line}.") from exc
            if len(result) > 256:
                raise ValueError("Segment limit is 256.")
        return tuple(result)


def analytic(case):
    """Compute ε-NTU duty and directly resolved terminal gaps in hot-flow order."""
    case.validate()
    cmin = min(case.ch, case.cc)
    ratio = cmin / max(case.ch, case.cc)
    ntu = case.ua / cmin
    inlet_gap = case.hot_in - case.cold_in
    if case.flow == "parallel":
        z = ntu * (1 + ratio)
        effectiveness = -math.expm1(-z) / (1 + ratio)
        left, right = inlet_gap, inlet_gap * math.exp(-z)
    else:
        delta = 1 - ratio
        z = ntu * delta
        f = ntu if delta == 0 else -math.expm1(-z) / delta
        divisor = 1 + ratio * f
        effectiveness = f / divisor
        large_gap = inlet_gap / divisor
        small_gap = large_gap * math.exp(-z)
        left, right = (large_gap, small_gap) if case.ch <= case.cc else (small_gap, large_gap)
    duty = cmin * inlet_gap * effectiveness
    lm = logmean(left, right) if inlet_gap else 0.0
    am = (left + right)/2
    # For near-identical ends, AM/LMTD can round to one or slightly below.
    # The ratio depends only on z=|ln(a/b)|, known before terminal rounding.
    if abs(z) < 0.01:
        z2 = z*z
        bias = z2*(1/12 - z2/720 + z2*z2/30240)
    else:
        bias = am/lm-1 if lm else 0.
    return {"flow": case.flow, "Ch_W_K": case.ch, "Cc_W_K": case.cc,
            "Th_in_C": case.hot_in, "Tc_in_C": case.cold_in,
            "UA_W_K": case.ua, "Cr": ratio, "NTU": ntu,
            "effectiveness": effectiveness,
            "Th_out_C": case.hot_in-duty/case.ch, "Tc_out_C": case.cold_in+duty/case.cc,
            "left_gap_K": left, "right_gap_K": right, "AM_K": am, "LMTD_K": lm,
            "Q_ntu_W": duty, "Q_lm_W": case.ua*lm, "Q_am_W": case.ua*am,
            "am_error_pct": (100*bias if duty else None)}


def volumes(case, cells):
    """Discretize area, increasing local resolution for high conductance."""
    case.validate()
    if not isinstance(cells, int) or not 1 <= cells <= 8192:
        raise ValueError("Target number of cells must be an integer in [1, 8192].")
    areas, conductances = [], []
    total_area = math.fsum(a for a, _ in case.segments)
    for area, u in case.segments:
        n = max(1, math.ceil(cells*area/total_area),
                math.ceil(2*u*area/min(case.ch, case.cc)))
        areas.extend([area/n/total_area]*n)
        conductances.extend([area*u/n]*n)
    x = np.r_[0, np.cumsum(areas)]
    x[-1] = 1.0
    return x, np.array(conductances)


def numerical(case, cells=128):
    """Simultaneous face-temperature solve. This path uses only cell conservation."""
    x, local_ua = volumes(case, cells)
    n = len(local_ua)
    # Each unknown measures heat lost/gained since its own inlet, in units
    # of Cmin times the inlet temperature span. Both inlet unknowns are zero.
    cmin = min(case.ch, case.cc)
    hot_scale, cold_scale = cmin / case.ch, cmin / case.cc
    size = 2*(n+1)
    row, col, val = [], [], []
    rhs = np.zeros(size)
    cold_face = 0 if case.flow == "parallel" else n
    row.extend((0, 1))
    col.extend((0, 2*cold_face+1))
    val.extend((1., 1.))
    sign = 1. if case.flow == "parallel" else -1.
    for k, conductance in enumerate(local_ua):
        h = 0.5*conductance/case.ch
        c = 0.5*conductance/case.cc
        faces = [2*k, 2*k+1, 2*k+2, 2*k+3]
        # Trapezoidal cell heat = UA * mean(face temperature gaps).
        rhs[2+2*k] = conductance / cmin
        rhs[3+2*k] = sign * conductance / cmin
        for eq, coeffs in ((2+2*k, [h-1,c,1+h,c]),
                           (3+2*k, [sign*h,sign*c-1,sign*h,1+sign*c])):
            row.extend([eq]*4)
            col.extend(faces)
            val.extend(coeffs)
    matrix = coo_matrix((val, (row, col)), shape=(size, size)).tocsc()
    theta = spsolve(matrix, rhs).reshape(-1, 2)
    span = case.hot_in - case.cold_in
    hot, cold = theta.T
    gap = (1 - hot_scale*hot - cold_scale*cold)*span
    q = local_ua*(gap[:-1]+gap[1:])/2
    hot_flux = np.diff(hot)*cmin*span
    cold_flux = sign*np.diff(cold)*cmin*span
    local_residual = max(np.max(np.abs(hot_flux-q)), np.max(np.abs(cold_flux-q)))
    return {"cells": n, "Q_fv_W": math.fsum(q), "Q_hot_W": math.fsum(hot_flux),
            "Q_cold_W": math.fsum(cold_flux), "max_cell_residual_W": float(local_residual)}, {
            "area_fraction": x, "hot_C": case.hot_in-span*hot_scale*hot,
            "cold_C": case.cold_in+span*cold_scale*cold, "gap_K": gap,
            "cumulative_duty_W": np.r_[0, np.cumsum(q)]}


def case_run(case, cells):
    exact = analytic(case)
    discrete, profile = numerical(case, cells)
    scale = min(case.ch,case.cc)*(case.hot_in-case.cold_in)
    error = abs(exact["Q_ntu_W"]-discrete["Q_fv_W"])
    return dict(exact, **discrete, fv_error_fraction_of_Qmax=(error/scale if scale else 0.)), profile
