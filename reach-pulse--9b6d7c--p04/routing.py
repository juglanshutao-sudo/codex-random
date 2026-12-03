"""Fixed-parameter Muskingum routing. Hours, cubic metres, cubic metres per second."""
from dataclasses import asdict, dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from math import exp, expm1, fsum, isfinite, log


def decimal_fraction(value):
    """Preserve text inputs exactly and use the displayed decimal for float callers."""
    if isinstance(value, Fraction):
        return value
    try:
        number = Decimal(str(value))
        binary = float(number)
    except (InvalidOperation, ValueError, OverflowError):
        raise ValueError("时间、权重必须为有限十进制数") from None
    if not isfinite(binary) or (not binary and number):
        raise ValueError("时间、权重超出浮点数范围")
    return Fraction(number) if number else Fraction(0)


class Reach:
    def __init__(self, k, x, dt):
        k, x, dt = map(decimal_fraction, (k, x, dt))
        if k <= 0 or dt <= 0 or not 0 <= x <= Fraction(1, 2):
            raise ValueError("要求 K > 0、步长 > 0 且 0 ≤ X ≤ 0.5")
        self.k, self.x, self.dt = map(float, (k, x, dt))
        if not isfinite((2 * self.k + self.dt) * 3600):
            raise ValueError("时间参数超出浮点数范围")
        lower, upper = 2 * k * x, 2 * k * (1 - x)
        self.exact_parameters = (str(k), str(x), str(dt))
        self.positive_for_every_event = lower <= dt <= upper
        denominator = dt + upper
        self.coefficients = tuple(float(v / denominator) for v in
                                  (dt - lower, dt + lower, upper - dt))

    @property
    def tau(self):
        return self.k * (1 - self.x)

    def storage(self, inlet, outlet):
        return 3600 * self.k * (self.x * inlet + (1 - self.x) * outlet)


def continuous_segment(reach, inlet, end_inlet, outlet, elapsed):
    """Exact solution at elapsed hours on a ramp of duration reach.dt."""
    slope = (end_inlet - inlet) / reach.dt
    decay = exp(-elapsed / reach.tau)
    # Use expm1 to retain a small ramp's integrated response.
    return (outlet * decay - inlet * expm1(-elapsed / reach.tau)
            + slope * (elapsed + reach.k * expm1(-elapsed / reach.tau)))


def stationary_point(reach, inlet, end_inlet, outlet):
    """An affine forcing has at most one interior extremum per interval."""
    slope = (end_inlet - inlet) / reach.dt
    scale = outlet - inlet + reach.k * slope
    if scale and slope:
        ratio = reach.tau * slope / scale
        if 0 < ratio < 1:
            elapsed = -reach.tau * log(ratio)
            if elapsed < reach.dt:
                return elapsed, continuous_segment(reach, inlet, end_inlet, outlet, elapsed)
    return None


@dataclass(frozen=True)
class Sample:
    step: int
    time_h: float
    in_m3_s: float
    out_m3_s: float
    exact_m3_s: float
    storage_m3: float
    step_residual_m3: float


def check_event(flow):
    if len(flow) < 2 or not all(isfinite(q) and q >= 0 for q in flow):
        raise ValueError("事件至少需要两个有限且非负的流量采样")
    if flow[0] != 0 or flow[-1] != 0:
        raise ValueError("单次事件的首尾入流必须为零，以便定义初态及退水段")


def route(reach, flow, limit=100_000):
    check_event(flow)
    a, b, c = reach.coefficients
    relative_cutoff = 1e-10
    inlet_peak = max(flow)
    cutoff = inlet_peak * relative_cutoff
    rows = [Sample(0, 0, 0, 0, 0, 0, 0)]
    exact_peak = exact_min = (0., 0.)  # (time, discharge)
    volume_in, volume_out = [], []
    while True:
        prev = rows[-1]
        step = prev.step + 1
        if step >= len(flow) and max(abs(prev.out_m3_s), abs(prev.exact_m3_s)) <= cutoff:
            break
        if step >= len(flow) + limit:
            raise ValueError("退水在 100000 个额外步内未衰减至阈值；请调整步长与 K 的比例")
        inlet = flow[step] if step < len(flow) else 0.
        outlet = a * inlet + b * prev.in_m3_s + c * prev.out_m3_s
        exact = continuous_segment(reach, prev.in_m3_s, inlet, prev.exact_m3_s, reach.dt)
        storage = reach.storage(inlet, outlet)
        vin = 1800 * reach.dt * (prev.in_m3_s + inlet)
        vout = 1800 * reach.dt * (prev.out_m3_s + outlet)
        residual = storage - prev.storage_m3 - (vin - vout)
        point = Sample(step, step * reach.dt, inlet, outlet, exact, storage, residual)
        if not all(map(isfinite, (point.time_h, outlet, exact, storage, residual))):
            raise ValueError("演算超出浮点数范围")
        rows.append(point)
        volume_in.append(vin)
        volume_out.append(vout)
        candidates = [(point.time_h, exact)]
        extremum = stationary_point(reach, prev.in_m3_s, inlet, prev.exact_m3_s)
        if extremum:
            candidates.append((prev.time_h + extremum[0], extremum[1]))
        exact_peak = max([exact_peak, *candidates], key=lambda p: p[1])
        exact_min = min([exact_min, *candidates], key=lambda p: p[1])
    peak = max(rows, key=lambda p: p.out_m3_s)
    trough = min(rows, key=lambda p: p.out_m3_s)
    reporting_threshold = inlet_peak * 1e-12
    first = next((p.step for p in rows if p.out_m3_s < -reporting_threshold), None)
    strict = next((p.step for p in rows if p.out_m3_s < 0), None)
    vin, vout = fsum(volume_in), fsum(volume_out)
    return rows, dict(k_h=reach.k, x=reach.x, dt_h=reach.dt,
                      k_h_fraction=reach.exact_parameters[0], x_fraction=reach.exact_parameters[1],
                      dt_h_fraction=reach.exact_parameters[2],
                      positive_for_every_event=reach.positive_for_every_event,
                      first_strict_negative_step=strict,
                      negative_reporting_threshold_m3_s=reporting_threshold,
                      first_negative_step=first, minimum_m3_s=trough.out_m3_s,
                      min_time_h=trough.time_h, exact_min_m3_s=exact_min[1],
                      exact_min_time_h=exact_min[0], peak_m3_s=peak.out_m3_s,
                      peak_time_h=peak.time_h, exact_peak_m3_s=exact_peak[1],
                      exact_peak_time_h=exact_peak[0], peak_error_m3_s=peak.out_m3_s-exact_peak[1],
                      peak_time_error_h=peak.time_h-exact_peak[0], volume_in_m3=vin,
                      volume_out_m3=vout, final_storage_m3=rows[-1].storage_m3,
                      budget_residual_m3=fsum((vin, -vout, -rows[-1].storage_m3)),
                      max_step_residual_m3=max(abs(row.step_residual_m3) for row in rows),
                      tail_steps=rows[-1].step - len(flow) + 1, tail_cutoff_m3_s=cutoff)


def row_dicts(rows):
    return [asdict(row) for row in rows]
