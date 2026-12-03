"""Post-registration model selection for stiffness and twist under fixed torque."""
import math

from scipy.optimize import brentq

from torsion import series_J


SUPPLEMENTAL_TERMS = 1024


def tolerance_fraction(percent):
    if not math.isfinite(percent) or percent < 1e-6 or percent > 1e8:
        raise ValueError("容差百分数应为 [1e-6, 1e8] 内的有限数")
    return percent/100


def approximation_J(ratio, method):
    if method == "thin_strip":
        candidate = ratio/3
    elif method == "green_eq10":
        candidate = (ratio-0.63)/3
    elif method == "polar_area_moment":
        candidate = ratio*(ratio**2+1)/12
    else:
        raise ValueError(f"未知近似 {method}")
    return candidate


def errors(ratio, method):
    reference = series_J(ratio,1,SUPPLEMENTAL_TERMS)[0]
    candidate = approximation_J(ratio,method)
    return {"J": candidate/reference-1, "twist": reference/candidate-1}


def point(ratio, torque_nm, percent):
    threshold = tolerance_fraction(percent)
    methods = {}
    for method in ("thin_strip","green_eq10","polar_area_moment"):
        metrics = {}
        for quantity, value in errors(ratio,method).items():
            if quantity=="twist" and torque_nm==0:
                metrics[quantity] = {"signed_error":None,"status":"undefined_zero_torque"}
            else:
                status = "within" if abs(value)<=threshold else "outside"
                metrics[quantity] = {"signed_error":value,"status":status}
        methods[method] = metrics
    return {"reference_terms":SUPPLEMENTAL_TERMS,"aspect_ratio":ratio,"torque_nm":torque_nm,"tolerance_pct":percent,"methods":methods}


def green_knots(lo, hi):
    """Partition |error| at its zero and interior stationary point, for either observable."""
    def coefficient(r):
        return 192/math.pi**5*math.fsum(math.tanh(k*math.pi*r/2)/k**5 for k in range(1,2*SUPPLEMENTAL_TERMS,2))
    def slope_numerator(r):
        # d[(r-s)/(r-c)]/dr has the sign of (r-s)c' - c + s.
        # Its derivative is (r-s)c'' < 0 for r>=1, s=.63.
        derivatives = []
        for k in range(1,2*SUPPLEMENTAL_TERMS,2):
            z = math.exp(-k*math.pi*r)
            derivatives.append((4*z/(1+z)**2)/k**4)
        slope = 96/math.pi**4*math.fsum(derivatives)
        return (r-.63)*slope - coefficient(r)+.63
    cuts = []
    for function in (lambda r:coefficient(r)-.63, slope_numerator):
        if function(lo)*function(hi)<0:
            cuts.append(brentq(function,lo,hi))
    return cuts


def envelope(method, quantity, knots, threshold, torque_nm):
    if quantity=="twist" and torque_nm==0:
        return {"status":"undefined_zero_torque","crossings":[],"within_intervals":None}

    def accepted(ratio):
        return abs(errors(ratio,method)[quantity])<=threshold

    changes, intervals = [], []
    start = knots[0] if accepted(knots[0]) else None
    for a,b in zip(knots,knots[1:]):
        at_left = accepted(a)
        if at_left==accepted(b):
            continue
        lo,hi = a,b
        while hi-lo>1e-7:
            mid = (lo+hi)/2
            if accepted(mid)==at_left:
                lo = mid
            else:
                hi = mid
        direction = "leave" if at_left else "enter"
        changes.append({"direction":direction,"bracket":[lo,hi],"search_segment":[a,b]})
        # Return endpoint on the passing side. Brackets retain the unresolved sliver.
        if at_left:
            intervals.append([start,lo])
            start = None
        else:
            start = hi
    if start is not None:
        intervals.append([start,knots[-1]])
    status = "crossing" if changes else ("all_within" if intervals else "all_outside")
    return {"status":status,"crossings":changes,"within_intervals":intervals}


def supplemental_study(ratios, torque_nm, percent):
    threshold = tolerance_fraction(percent)
    if not math.isfinite(torque_nm) or abs(torque_nm)>1e12:
        raise ValueError("附加选型扭矩须为有限数且绝对值不超过 1e12 N·m")
    domain = [min(ratios), max(ratios)]
    methods = {}
    for method in ("thin_strip","green_eq10"):
        knots = list(ratios)
        if method=="green_eq10":
            knots.extend(green_knots(*domain))
        knots = sorted(set(knots))
        methods[method] = {quantity:envelope(method,quantity,knots,threshold,torque_nm)
                           for quantity in ("J","twist")}
    rows = []
    for r in sorted(set(ratios)|{12.8}):
        result = point(r,torque_nm,percent)
        for method, quantities in result["methods"].items():
            for quantity, data in quantities.items():
                rows.append({"ratio":r,"case_set":"registered_geometry" if r in ratios else "review_probe",
                             "torque_nm":torque_nm,"tolerance_pct":percent,"method":method,
                             "quantity":quantity,**data})
    return {"role":"supplemental","reference_terms":SUPPLEMENTAL_TERMS,"ratio_domain":domain,"torque_nm":torque_nm,"tolerance_pct":percent,
            "methods":methods}, rows
