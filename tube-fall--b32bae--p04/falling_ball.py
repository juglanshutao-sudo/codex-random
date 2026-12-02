"""Falling sphere calculations. SI internally, file fields specify laboratory units."""
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
G = 9.80665
FIELDS = ("d_mm", "D_mm", "rho_s_kg_m3", "rho_f_kg_m3", "L_mm", "t_s")


def number(x, name):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
        raise ValueError(f"{name} must be a finite number")
    return x


def faxen(r):
    return 1 - 2.10444*r + 2.08877*r**3 - 0.94813*r**5


def dfaxen(r):
    return -2.10444 + 3*2.08877*r**2 - 5*0.94813*r**4


def haberman_sayre(r):
    """Speed factor, reciprocal of Phetmatsri et al. Eq. 6 (rounded coefficients)."""
    return (1 - 2.105*r + 2.0865*r**3 - 1.7068*r**5 + .72603*r**6) / (1 - .75857*r**5)


def band(r):
    if r <= .31:
        return "small"
    return "strong" if r >= .80 else "middle"


def read_table():
    with (ROOT / "data/phetmatsri_2013.csv").open(encoding="utf-8") as f:
        return [{k: float(v) for k, v in row.items()} for row in csv.DictReader(f)]


def compare(r, k, uk, ur):
    for name, x in (("lambda", r), ("k", k), ("U_k", uk), ("U_lambda", ur)):
        number(x, name)
    if not (0 <= ur and 0 <= r-ur <= r+ur < 1 and k > uk >= 0):
        raise ValueError("require 0 <= lambda-U_lambda <= lambda+U_lambda < 1 and k > U_k >= 0")
    f = faxen(r)
    # F' is a quadratic in r² with negative discriminant and negative leading coefficient.
    ratio_min = (k-uk)*faxen(r+ur)
    ratio_max = (k+uk)*faxen(r-ur)
    result = {"lambda": r, "group": band(r), "k": k, "U_k": uk, "U_lambda": ur,
              "speed_observed": 1/k, "speed_observed_lo": 1/(k+uk),
              "speed_observed_hi": 1/(k-uk), "F_faxen5": f,
              "faxen_ratio_box_lo": ratio_min, "faxen_ratio_box_hi": ratio_max,
              "faxen_box_contains_one": ratio_min <= 1 <= ratio_max}
    # Eq. 6 is only used through the last geometry in the published table.
    methods = {"stokes": 1.0, "faxen": f}
    if r <= .92:
        methods["hs"] = haberman_sayre(r)
    for name, speed in methods.items():
        result[f"{name}_ratio"] = k*speed
        result[f"{name}_error_pct"] = 100*(k*speed - 1)
        result[f"{name}_in_k_interval"] = k-uk <= 1/speed <= k+uk
    return result


def literature():
    out = []
    for a in read_table():
        row = compare(a["lambda"], a["k"], a["U_k"], a["U_lambda"])
        row.update(d_mm=a["d_mm"], D_mm=a["D_mm"])
        exact = a["d_mm"]/a["D_mm"]
        row.update(lambda_from_geometry=exact, faxen_error_using_geometry_pct=100*(faxen(exact)*a["k"]-1))
        out.append(row)
    return out


def diameter_extrema(dlo, dhi, diameter):
    """Extrema of d²F(d/D) in mm² at fixed D, including all interior extrema."""
    def slope(r):
        return 2*faxen(r) + r*dfaxen(r)

    choices = [dlo, dhi]
    # The degree-five polynomial slope has three positive roots by Descartes'
    # sign rule and the three disjoint sign-changing brackets.
    for lower, upper in ((.4, .5), (.6, .7), (.9, .95)):
        lower_sign = slope(lower) > 0
        for _ in range(54):
            mid = (lower+upper)/2
            if (slope(mid) > 0) == lower_sign:
                lower = mid
            else:
                upper = mid
        d = diameter*(lower+upper)/2
        if dlo < d < dhi:
            choices.append(d)
    values = [d*d*faxen(d/diameter) for d in choices]
    return min(values), max(values)


def estimate(values):
    d, diameter, solid, fluid, length, t = values
    speed = length*1e-3/t
    stokes = (solid-fluid)*G*(d*1e-3)**2/(18*speed)
    return speed, stokes, stokes*faxen(d/diameter)


def box(values, widths):
    lo = [v-w for v, w in zip(values, widths)]
    hi = [v+w for v, w in zip(values, widths)]
    if min(lo) <= 0 or hi[0] >= lo[1] or lo[2] <= hi[3]:
        raise ValueError("halfwidths cross a physical boundary (positive inputs, d < D, rho_s > rho_f)")
    # At fixed d, F grows with D. Density contrast, time and inverse travel
    # length are positive and monotone. mm² / mm converts to metres by 1e-3.
    scale_lo = G*1e-3/18*(lo[2]-hi[3])*lo[5]/hi[4]
    scale_hi = G*1e-3/18*(hi[2]-lo[3])*hi[5]/lo[4]
    geom_lo = diameter_extrema(lo[0], hi[0], lo[1])[0]
    geom_hi = diameter_extrema(lo[0], hi[0], hi[1])[1]
    return {"stokes_Pa_s": [scale_lo*lo[0]**2, scale_hi*hi[0]**2],
            "faxen_Pa_s": [scale_lo*geom_lo, scale_hi*geom_hi],
            "lambda": [lo[0]/hi[1], hi[0]/lo[1]]}


def measure(data):
    if not isinstance(data, dict):
        raise ValueError("expected a JSON object")
    values = [number(data.get(key), key) for key in FIELDS]
    d, diameter, solid, fluid, _, _ = values
    if min(values) <= 0 or d >= diameter or solid <= fluid:
        raise ValueError("require positive inputs, d_mm < D_mm and rho_s_kg_m3 > rho_f_kg_m3")
    r = d/diameter
    f = faxen(r)
    speed, stokes, corrected = estimate(values)
    re = fluid*speed*d*1e-3/corrected
    context = {}
    for key in ("temperature_C", "eccentricity_mm", "nearest_end_clearance_mm"):
        context[key] = None if data.get(key) is None else number(data[key], key)
    if context["temperature_C"] is not None and context["temperature_C"] < -273.15:
        raise ValueError("temperature_C below absolute zero")
    off = context["eccentricity_mm"]
    if off is not None and not 0 <= off <= (diameter-d)/2:
        raise ValueError("eccentricity_mm must be within radial clearance")
    end = context["nearest_end_clearance_mm"]
    if end is not None and end < 0:
        raise ValueError("nearest_end_clearance_mm must be nonnegative")
    timing = data.get("timing", "unknown")
    if timing not in ("checked_terminal", "full_travel", "unknown"):
        raise ValueError("timing must be checked_terminal, full_travel or unknown")
    context["timing"] = timing
    warnings = []
    if r > .31:
        warnings.append("超出本实测小直径比组；五次式为截断近似。")
    if re >= .1:
        warnings.append("按修正黏度估算的 Re≥0.1，需检查惯性修正。")
    if timing != "checked_terminal":
        warnings.append("终端速度未由相邻计时段核实。")
    if end is None or end < diameter:
        warnings.append("最近端部距离未知或小于一管径；此估计未包含端部效应。")
    if off is None or off > 0:
        warnings.append("球的居中条件待核实，或存在偏心。")
    if context["temperature_C"] is None:
        warnings.append("温度未记录；跨实验对照需补充温度。")
    widths = data.get("halfwidths")
    bounds = None
    if widths is not None:
        if not isinstance(widths, dict) or set(widths) != set(FIELDS):
            raise ValueError("halfwidths must give all six named absolute input halfwidths, or be null")
        width_values = [number(widths[k], k) for k in FIELDS]
        if min(width_values) < 0:
            raise ValueError("halfwidths must be nonnegative")
        bounds = box(values, width_values)
    else:
        warnings.append("缺少完整输入半宽，黏度区间未定。")
    perturb = {}
    for name, factor in (("minus_1pct", .99), ("plus_1pct", 1.01)):
        test_D = diameter*factor
        perturb[name] = 100*(faxen(d/test_D)/f-1) if test_D > d else None
    out = {"label": data.get("label"), "lambda": r, "speed_m_s": speed, "F_faxen5": f,
           "stokes_Pa_s": stokes, "faxen_Pa_s": corrected, "Re_using_faxen": re,
           "dln_mu_dln_D": -r*dfaxen(r)/f, "dln_mu_dln_d": 2 + r*dfaxen(r)/f,
           "D_perturb_mu_change_pct": perturb, "input_box_bounds": bounds,
           "conditions": context, "warnings": warnings}
    if data.get("calibration_speed_factor") is not None:
        factor = number(data["calibration_speed_factor"], "calibration_speed_factor")
        if factor <= 0:
            raise ValueError("calibration_speed_factor must be positive")
        out.update(calibration_speed_factor=factor, calibration_implied_Pa_s=factor*stokes,
                   faxen_vs_calibration_error_pct=100*(f/factor-1))
    return out


def load_measurement(path):
    return measure(json.loads(Path(path).read_text(encoding="utf-8")))
