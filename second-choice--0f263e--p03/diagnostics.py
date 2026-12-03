"""Simultaneous finite-sample moment bounds for the stationary switching model."""
import math
from model import validate_log


def rate_bounds(successes, trials, alpha):
    if trials == 0:
        return 0.0, 1.0
    radius = math.sqrt(math.log(8/alpha)/(2*trials))
    return max(0.0, successes/trials-radius), min(1.0, successes/trials+radius)


def diagnose(counts, fitted, alpha=0.05):
    # Four observable Bernoulli means. A union bound does not assume AB marginals independent.
    validate_log(counts)
    n, primary_a, primary_b = counts.get("AB", (0,0,0))
    report = {}
    for i,(name,state,col,source,other) in enumerate((
        ("A_to_B","B",2,primary_a,primary_b), ("B_to_A","A",1,primary_b,primary_a)
    )):
        row = counts.get(state,(0,0,0))
        width = row[0]
        src = rate_bounds(source,n,alpha)
        dest = rate_bounds(other,n,alpha)
        single = rate_bounds(row[col],width,alpha)
        numerator = (single[0]-dest[1],single[1]-dest[0])
        # Conservative projection of a rectangle of plausible means through the moment equation.
        lower = max(0.0,numerator[0])/src[1] if src[1] else 0.0
        upper = min(1.0,numerator[1]/src[0]) if src[0] else (1.0 if numerator[1]>=0 else -1.0)
        interval = [lower,upper] if lower <= upper else None
        raw = fitted["raw"][i]
        flags = []
        if raw is None:
            flags.append("sample_moment_unavailable")
        if interval is None:
            flags.append("moment_box_incompatible")
        elif interval[1]-interval[0] >= .5:
            flags.append("wide_bound_at_least_half")
        clipped = raw is not None and (raw < 0 or raw > 1)
        if clipped:
            flags.append("raw_moment_clipped")
        report[name] = dict(both_slots=n, both_source_sales=source, single_state=state,
                            single_slots=width, single_sales=row[col], clipped=clipped,
                            simultaneous_bound=interval, warnings=flags)
    return report


def symmetric_model(counts, fitted):
    a,b = fitted["p_A"],fitted["p_B"]
    if a is None:
        return None
    denominator = numerator = 0
    for state,idx,base,source in [("B",2,b,a),("A",1,a,b)]:
        row = counts.get(state,(0,0,0))
        numerator += (row[idx]-row[0]*base)*source
        denominator += row[0]*source*source
    if not denominator:
        return None
    r = min(1,max(0,numerator/denominator))
    return a,b,r,r
