"""Small-angle uniform-rod model. SI units throughout."""
import csv
import math
from statistics import fmean

TAU = 2 * math.pi


def positive(value, label):
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{label} 必须是有限正数")
    return value


def radial_scale(length):
    return positive(length, "杆长") / math.sqrt(12)


def within(a, b):
    return abs(a - b) <= 8 * max(math.ulp(a), math.ulp(b))


def period(length, h, gravity):
    k = radial_scale(length)
    positive(gravity, "参考重力")
    positive(h, "半径")
    if h > length / 2 and not within(h, length/2):
        raise ValueError("支点在杆外")
    return TAU * math.sqrt((h + k*(k/h)) / gravity)


def inversion(length, t, gravity):
    """Stable small root; roundoff at a double root tested in period space."""
    k = radial_scale(length)
    positive(t, "周期")
    positive(gravity, "参考重力")
    minimum = period(length, k, gravity)
    if within(t, minimum):
        return "double", [k]
    if t < minimum:
        return "no_real_root", []
    ell = gravity * (t / TAU)**2
    large = (ell + math.sqrt((ell-2*k)*(ell+2*k))) / 2
    small = k * (k / large)
    if large > length/2 and not within(large, length/2):
        return "outer_off_rod", [small, large]
    return "two_on_rod", [small, large]


def model_pair(length, a, b):
    k = radial_scale(length)
    ha, hb = abs(a), abs(b)
    for x in (ha, hb):
        positive(x, "支点半径")
        if x > length / 2 and not within(x, length/2):
            raise ValueError("支点在杆外")
    if a*b > 0:
        return "same_side"
    if within(ha, hb):
        return "double" if within(ha, k) else "mirror"
    return "conjugate" if within(ha*hb, k*k) else "unequal_periods"


def read_measurements(path, length):
    radial_scale(length)
    values = {}
    with open(path, encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or not {"x_m","cycles","elapsed_s"} <= set(reader.fieldnames):
            raise ValueError("表头须含 x_m,cycles,elapsed_s")
        for line, row in enumerate(reader, start=2):
            try:
                x = float(row["x_m"])
                n = int(row["cycles"])
                elapsed = positive(float(row["elapsed_s"]), "计时")
                if n <= 0 or not math.isfinite(x) or x == 0 or abs(x) > length / 2:
                    raise ValueError("要求非零杆内坐标、正整数周期数")
                if x in values:
                    raise ValueError("孔位重复，请先合并同孔计时")
                values[x] = positive(elapsed / n, "单周期")
            except (ValueError, TypeError, OverflowError) as exc:
                raise ValueError(f"第 {line} 行无效，{exc}") from exc
    if len(values) < 2:
        raise ValueError("至少需要两个孔位")
    return sorted(values.items())


def crossings(data, target):
    """No bridge between the disconnected halves; report flat segments distinctly."""
    hits, flats = set(), []
    for side in (-1, 1):
        points = sorted((abs(x), t) for x,t in data if x*side > 0)
        hits.update(side*h for h,t in points if t == target)
        for (a, ta), (b, tb) in zip(points, points[1:]):
            if ta == tb == target:
                flats.append([side*a, side*b])
            if min(ta,tb) < target < max(ta,tb):
                hits.add(side*(a+(b-a)*(target-ta)/(tb-ta)))
    return sorted(hits), flats


def analyze(data, length, target):
    k = radial_scale(length)
    positive(target, "水平线周期")
    hits, flats = crossings(data, target)
    groups = {(s,b): [] for s in (-1,1) for b in ("inner","outer","double")}
    for x in hits:
        h = abs(x)
        branch = "double" if within(h,k) else ("inner" if h < k else "outer")
        groups[(-1 if x < 0 else 1,branch)].append(x)
    # A continuum blocks its own side/branch, including every branch it spans.
    blocked = set()
    for a, b in flats:
        side = -1 if a < 0 else 1
        lo, hi = sorted((abs(a), abs(b)))
        if lo < k:
            blocked.add((side, "inner"))
        if hi > k:
            blocked.add((side, "outer"))
        if (lo <= k <= hi) or within(lo,k) or within(hi,k):
            blocked.add((side, "double"))
    measured_tangencies = {x for x, t in data if t == target and within(abs(x), k)}
    pairs = []
    for branch, other in (("inner","outer"),("outer","inner"),("double","double")):
        left, right = groups[-1,branch], groups[1,other]
        if (-1,branch) in blocked or (1,other) in blocked:
            continue
        if len(left) == len(right) == 1:
            a,b = left[0],right[0]
            if branch == "double" and not {a,b} <= measured_tangencies:
                continue
            pairs.append({"kind":"tangent" if branch == "double" else "cross_branch","left_x_m":a,"right_x_m":b,"distance_m":b-a,
                          "g_m_s2":(b-a)*(TAU/target)**2,
                          "relative_product_residual":abs(a*b)/(k*k)-1})
    u = [x*x for x,t in data]
    v = [abs(x)*t*t for x,t in data]
    mu, mv = fmean(u), fmean(v)
    denom = sum((z-mu)**2 for z in u)
    slope = sum((z-mu)*(w-mv) for z,w in zip(u,v))/denom if denom else None
    fit = TAU**2 / slope if slope is not None and slope > 0 else None
    has_ambiguous = bool(flats) or any(len(points) > 1 for points in groups.values())
    if len(pairs) > 1 and any(p["kind"] == "tangent" for p in pairs):
        has_ambiguous = True
    return {"target_period_s":target, "crossings_x_m":hits, "flat_segments_x_m":flats,
            "status":"ambiguous" if has_ambiguous else ("two_pairs" if len(pairs)==2 else
                      "one_pair" if pairs else "no_identifiable_pair"),
            "pairs":pairs,"fit_g_m_s2":fit,"sample_count":len(data),
            "fit_free_intercept_s2_m":mv-slope*mu if slope is not None else None}


def make_grid(length, step, gravity, cycles, timer_half_width, rng):
    radial_scale(length)
    positive(step, "孔距")
    positive(gravity, "重力")
    if cycles < 1 or not math.isfinite(timer_half_width) or timer_half_width < 0:
        raise ValueError("周期数须为正，计时半宽须有限且非负")
    count = math.floor(length/(2*step) + 1e-12)
    if count < 1 or count > 10000:
        raise ValueError("每侧孔数须在 1 到 10000 内")
    rows = []
    for i in range(-count, count+1):
        if i:
            x = math.copysign(min(abs(i)*step,length/2),i)
            measured = cycles*period(length,abs(x),gravity) + rng.uniform(-timer_half_width,timer_half_width)
            rows.append((x, cycles, positive(measured, "扰动后计时")))
    return rows


def two_period_gravity(length, x1, x2, t1, t2, error):
    """Eliminate the common inertia using two independently timed pivots."""
    radial_scale(length)
    for x in (x1, x2):
        if positive(abs(x), "孔位半径") > length/2:
            raise ValueError("支点在杆外")
    for t in (t1,t2):
        positive(t, "周期")
    if not math.isfinite(error) or error < 0 or error >= min(t1,t2):
        raise ValueError("单周期计时误差半宽须非负且小于两个周期")
    (small, ts), (large, tl) = sorted([(abs(x1),t1),(abs(x2),t2)])
    if within(small,large):
        return {"status":"equal_radii","g_m_s2":None,"interval_m_s2":None}
    numerator = TAU**2*(large-small)*(large+small)
    center = large*tl**2 - small*ts**2
    lo = large*(tl-error)**2 - small*(ts+error)**2
    hi = large*(tl+error)**2 - small*(ts-error)**2
    estimate = numerator/center if center > 0 else None
    if hi <= 0:
        return {"status":"incompatible_positive_g","g_m_s2":None,"interval_m_s2":None}
    return {"status":"bounded" if lo > 0 else "unbounded_above",
            "g_m_s2":estimate,"interval_m_s2":[numerator/hi,numerator/lo if lo > 0 else None]}
