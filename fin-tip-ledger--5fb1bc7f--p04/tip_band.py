"""Invert the monotone fin heat-rate error to obtain closed ratio intervals."""
from math import exp, isfinite, nextafter, inf

from tip_boundary import TipBoundary, probe


def tolerance_band(model, z, tolerance):
    """For effective tip parameter z, solve |d*(z-b)/(t+b)| <= tolerance."""
    if type(tolerance) not in (float, int) or not isfinite(tolerance) or tolerance < 0:
        raise ValueError("容限必须为非负有限数，相对误差 1% 输入 0.01")
    t, s = model.t, model.s
    if tolerance == 0:
        return {"lower":z/s, "upper":z/s}
    # sech²(M) remains accurate even when tanh(M) rounds to one.
    q = exp(-model.M)
    d = (2*q/(1+q*q))**2/(1+t*z)
    lower = max(0.0,(d*z-tolerance*t)/(d+tolerance)/s)
    upper = None if tolerance >= d else (d*z+tolerance*t)/(d-tolerance)/s
    if not isfinite(lower) or (upper is not None and not isfinite(upper)):
        raise ValueError("有限容差边界超出双精度范围")
    return {"lower":lower, "upper":upper}


def belongs(band, rho):
    return band["lower"]<=rho and (band["upper"] is None or rho<=band["upper"])


def adjacent_points(edge, width):
    step = .001*max(1.0, edge)
    if width is not None and width>0:
        step = min(step,width/4)
    if edge > 0:
        below = max(0,edge-min(step,edge/2))
        yield "below", min(below, nextafter(edge,0))
    yield "at",edge
    yield "above",max(edge+step, nextafter(edge,inf))


def evaluate_band(case, tolerance):
    model = TipBoundary.from_case(case)
    rho = case.h_tip_W_m2K/case.h_side_W_m2K
    intervals, witnesses = {}, []
    for method,z in (("adiabatic",0),("corrected",model.u)):
        band = tolerance_band(model,z,tolerance)
        lo,hi = band["lower"],band["upper"]
        width = None if hi is None else hi-lo
        intervals[method] = {**band, "input_within":belongs(band,rho)}
        edges = [("lower",lo)]
        if hi is not None:
            edges = [("singleton",lo)] if lo==hi else [("lower",lo),("upper",hi)]
        samples = [("input","given",rho)]
        for label,edge in edges:
            samples.extend((label,position,x) for position,x in adjacent_points(edge,width))
        for label,position,x in samples:
            row = probe(case,label,position,x)
            witnesses.append(dict(method=method, **row, within_interval=belongs(band,x)))
    report = dict(**model.report(case), tolerance=tolerance, intervals=intervals,
                  upper_null_means="unbounded", endpoints="inclusive")
    return report,witnesses
