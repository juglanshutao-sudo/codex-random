"""Exact-integer DF1 cascade with signed binary fixed-point state."""
from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction
import cmath
import math


def integer(value, low, high, name):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} requires an integer in [{low}, {high}]")
    return value


def numbers(value, length, name):
    if not isinstance(value, list) or len(value) != length:
        raise ValueError(f"{name} requires an array with {length} entries")
    return value


def coefficient(value):
    if type(value) not in (int, Decimal, float):
        raise ValueError("sos coefficients must be JSON numbers")
    value = Decimal(str(value))
    if not value.is_finite() or len(value.as_tuple().digits) > 100 or abs(value.adjusted()) > 100:
        raise ValueError("sos coefficient exceeds decimal range or precision (100)")
    return Fraction(value)


def rounded(n, d, mode):
    """Round the rational n/d directly, with d positive."""
    if mode == "toward_zero":
        return (1 if n >= 0 else -1) * (abs(n) // d)
    floor, rem = divmod(n, d)
    if mode == "floor":
        return floor
    return floor + (2 * rem > d or (2 * rem == d and floor % 2 == 1))


@dataclass(frozen=True)
class Format:
    width: int
    frac: int

    @classmethod
    def read(cls, data, name):
        width, frac = numbers(data, 2, name)
        width = integer(width, 2, 32, name + " width")
        return cls(width, integer(frac, 0, width - 1, name + " fractional bits"))

    @property
    def lo(self):
        return -(1 << (self.width - 1))

    @property
    def hi(self):
        return -self.lo - 1

    def narrow(self, code, mode):
        if self.lo <= code <= self.hi:
            return code, False
        if mode == "wrap":
            return (code - self.lo) % (1 << self.width) + self.lo, True
        return max(self.lo, min(self.hi, code)), True


def poles(row):
    p, q = row[-2:]
    disc = p*p - 4*q
    if disc < 0:
        pole = complex(-float(p)/2, math.sqrt(float(-disc))/2)
        roots = [pole, pole.conjugate()]
    else:
        larger = (-float(p) - math.copysign(math.sqrt(float(disc)), float(p)))/2
        roots = [complex(larger), complex(float(q)/larger if larger else 0)]
    # Strict Jury conditions for the real monic second-order denominator.
    return {"roots": [[r.real, r.imag] for r in roots], "max_radius": max(map(abs, roots)),
            "strictly_stable": abs(q) < 1 and 1+p+q > 0 and 1-p+q > 0}


def section(raw, fmt, rounding, overflow):
    b0,b1,b2,a0,a1,a2 = map(coefficient, numbers(raw, 6, "sos row"))
    if not a0:
        raise ValueError("sos a0 must be nonzero")
    ideal = [v/a0 for v in (b0,b1,b2,a1,a2)]
    if any(abs(v) > 10**12 for v in ideal):
        raise ValueError("normalized coefficient magnitude exceeds 1e12")
    codes, exceeded = [], []
    for i, coeff in enumerate(ideal):
        scaled = coeff * (1 << fmt.frac)
        code, over = fmt.narrow(rounded(scaled.numerator, scaled.denominator, rounding), overflow)
        codes.append(code)
        if over:
            exceeded.append(("b0","b1","b2","a1","a2")[i])
    actual = [Fraction(c, 1 << fmt.frac) for c in codes]
    return ideal, actual, codes, {
        "normalized": list(map(float, ideal)), "coeff_codes": codes,
        "quantized_values": list(map(float, actual)), "coeff_overflow": exceeded,
        "ideal": poles(ideal), "quantized": poles(actual)}


def linear_gain(rows, cosine, sine):
    # The normalized coefficients are exact rationals. At the three cardinal
    # grid points so are the angles' sine and cosine. Elsewhere these represent
    # the sampled trig values exactly, retaining residuals in the polynomial.
    squared_gain = Fraction(1)
    for b0, b1, b2, a1, a2 in rows:
        den_real = a1 + (1+a2)*cosine
        den_imag = (a2-1)*sine
        den_squared = den_real**2 + den_imag**2
        threshold = (1 + abs(a1) + abs(a2)) / 10**14
        if den_squared <= threshold**2:
            return None
        num_real = b1 + (b0+b2)*cosine
        num_imag = (b2-b0)*sine
        squared_gain *= (num_real**2 + num_imag**2) / den_squared
    # The cascade's squared magnitude can underflow/overflow binary64 even
    # when its magnitude fits. Convert only after the final square root.
    with localcontext() as context:
        context.prec = 40
        magnitude = (Decimal(squared_gain.numerator) / Decimal(squared_gain.denominator)).sqrt()
    return float(magnitude)


def frequency_grid(ideal, actual, intervals):
    rows = []
    peak = None
    for i in range(intervals+1):
        z = {0:1+0j, intervals:-1+0j}.get(i)
        if z is None:
            z = -1j if 2*i == intervals else cmath.exp(-1j*math.pi*i/intervals)
        cosine, sine = Fraction(z.real), Fraction(z.imag)
        g0, g1 = (linear_gain(c,cosine,sine) for c in (ideal,actual))
        freq = i/(2*intervals)
        delta = None if g0 is None or g1 is None else abs(g0-g1)
        rows.append({"cycles_per_sample":freq,"ideal_gain":g0,"quantized_gain":g1,"absolute_error":delta})
        if delta is not None and (peak is None or delta > peak["absolute"]):
            peak = {"cycles_per_sample":freq, "absolute":delta}
    return rows, peak


def linear_step(rows, state, x):
    for k,(b0,b1,b2,a1,a2) in enumerate(rows):
        x1,x2,y1,y2 = state[k]
        y = b0*x + b1*x1 + b2*x2 - a1*y1 - a2*y2
        state[k] = (x,x1,y,y1)
        x = y
    return x if math.isfinite(x) else None


def section_mac(terms, acc_fmt, overflow):
    """Each complete integer product is added to the running product-scale sum."""
    wide_sum = sum(terms)
    if acc_fmt is None:
        return wide_sum, wide_sum, []
    acc = 0
    events = []
    for label, term in zip(("b0","b1","b2","-a1","-a2"), terms):
        acc, exceeded = acc_fmt.narrow(acc + term, overflow)
        if exceeded:
            events.append(label)
    return acc, wide_sum, events


def step(codes, state, x, state_fmt, coeff_frac, rounding, overflow, acc_fmt=None):
    result = []
    next_state = []
    for coeff, (x1,x2,y1,y2) in zip(codes,state):
        b0,b1,b2,a1,a2 = coeff
        terms = (b0*x, b1*x1, b2*x2, -a1*y1, -a2*y2)
        acc, wide, mac_events = section_mac(terms, acc_fmt, overflow)
        raw = rounded(acc, 1 << coeff_frac, rounding)
        y, over = state_fmt.narrow(raw, overflow)
        next_state.append((x,x1,y,y1))
        result.append({"accumulator":acc, "wide_sum":wide, "mac_overflows":mac_events,
                       "prelimit_code":raw, "output_code":y,
                       "overflow":over, "rail":y in (state_fmt.lo,state_fmt.hi),
                       "state_after":next_state[-1]})
        x = y
    return tuple(next_state), x, result


def census(codes, sf, cf, rounding, overflow, acc_fmt):
    """Classify all zero-input output-history pairs once using a functional graph."""
    labels = {}
    orbits = []
    for y1 in range(sf.lo, sf.hi + 1):
        for y2 in range(sf.lo, sf.hi + 1):
            seed = (y1, y2)
            if seed in labels:
                continue
            path = []
            local = {}
            node = seed
            while node not in local and node not in labels:
                local[node] = len(path)
                path.append(node)
                p, q = node
                state = ((0,0,p,q),)
                _, y, _ = step(codes,state,0,sf,cf.frac,rounding,overflow,acc_fmt)
                node = (y,p)
            if node in local:
                entry = local[node]
                cycle = path[entry:]
                start = cycle.index(min(cycle))
                orbits.append({"cycle_y_codes":cycle[start:] + cycle[:start], "period":len(cycle),
                               "basin_size":len(cycle), "max_transient":0})
                idx = len(orbits)-1
                for pair in cycle:
                    labels[pair] = (idx,0)
                path = path[:entry]
            idx, distance = labels[node]
            orbit = orbits[idx]
            for pair in reversed(path):
                distance += 1
                labels[pair] = (idx,distance)
            orbit["basin_size"] += len(path)
            orbit["max_transient"] = max(orbit["max_transient"], distance)
    return {"num_histories":len(labels), "longest_transient":max(r["max_transient"] for r in orbits),
            "orbits":sorted(orbits, key=lambda r:r["cycle_y_codes"][0])}


def analyze(data):
    if not isinstance(data,dict):
        raise ValueError("expected a JSON object")
    allowed = {"sos","coeff_format","state_format","rounding","overflow","input_codes",
               "initial_state_codes","zero_budget","response_intervals","accumulator_bits","census"}
    if diff := set(data)-allowed:
        raise ValueError(f"unknown field: {sorted(diff)[0]}")
    for key in ("sos","coeff_format","state_format","input_codes"):
        if key not in data:
            raise ValueError(f"missing field: {key}")
    cf = Format.read(data["coeff_format"], "coeff_format")
    sf = Format.read(data["state_format"], "state_format")
    rounding, overflow = data.get("rounding","nearest_even"), data.get("overflow","saturate")
    if rounding not in ("nearest_even","toward_zero","floor"):
        raise ValueError("rounding must be nearest_even, toward_zero or floor")
    if overflow not in ("saturate","wrap"):
        raise ValueError("overflow must be saturate or wrap")
    sos = data["sos"]
    if not isinstance(sos,list) or not 1 <= len(sos) <= 8:
        raise ValueError("sos requires 1 to 8 section rows")
    stimulus = data["input_codes"]
    if not isinstance(stimulus,list) or len(stimulus) > 4096:
        raise ValueError("input_codes requires at most 4096 signed integer codes")
    for x in stimulus:
        integer(x, sf.lo, sf.hi, "input_codes")
    initial = data.get("initial_state_codes", [[0]*4 for _ in sos])
    state = tuple(tuple(integer(v, sf.lo, sf.hi, "initial_state_codes") for v in
                        numbers(row,4,"initial_state_codes row")) for row in
                  numbers(initial,len(sos),"initial_state_codes"))
    budget = integer(data.get("zero_budget",256), 0, 4096, "zero_budget")
    intervals = integer(data.get("response_intervals",64), 1, 2048, "response_intervals")
    acc_fmt = None
    if "accumulator_bits" in data:
        acc_fmt = Format(integer(data["accumulator_bits"],2,80,"accumulator_bits"),0)
    do_census = data.get("census",False)
    if type(do_census) is not bool:
        raise ValueError("census requires a JSON boolean")
    if do_census and (len(sos) != 1 or sf.width > 6):
        raise ValueError("census requires a single section and a state width of at most 6")
    sections = [section(row,cf,rounding,overflow) for row in sos]
    ideal = [tuple(map(float,s[0])) for s in sections]
    actual = [tuple(map(float,s[1])) for s in sections]
    codes = [s[2] for s in sections]
    scale = 1 << sf.frac
    float_state = [tuple(v/scale for v in row) for row in state]
    actual_state = float_state.copy()
    trace, overflows, rails, mac_overflows = [], [], [], []

    def tick(x, phase):
        nonlocal state
        index = len(trace)
        state,y,details = step(codes,state,x,sf,cf.frac,rounding,overflow,acc_fmt)
        reference = linear_step(ideal,float_state,x/scale)
        actual_linear = linear_step(actual,actual_state,x/scale)
        trace.append({"index":index, "phase":phase, "input_code":x, "output_code":y,
                      "output_real":y/scale, "ideal_output_real":reference,
                      "quantized_linear_output_real":actual_linear,"sections":details})
        for k,row in enumerate(details):
            for term in row["mac_overflows"]:
                mac_overflows.append([index,k,term])
            if row["overflow"]:
                overflows.append([index,k])
            if row["rail"]:
                rails.append([index,k])
    for x in stimulus:
        tick(x,"input")
    seen = {}
    for t in range(budget+1):
        if not any(any(row) for row in state):
            tail = {"status":"rest","start":t,"period":1,"output_cycle_codes":[0],"output_persists":False}
            break
        if state in seen:
            start = seen[state]
            outputs = [r["output_code"] for r in trace[len(stimulus)+start:]]
            tail = {"status":"cycle","start":start,"period":t-start,"output_cycle_codes":outputs,
                    "output_persists":any(outputs),"repeated_state_codes":state}
            break
        if t == budget:
            tail = {"status":"budget","start":None,"period":None}
            break
        seen[state] = t
        tick(0,"zero")
    tail["steps"] = t
    response, peak = frequency_grid([s[0] for s in sections], [s[1] for s in sections], intervals)
    report = {"sections":[s[3] for s in sections], "trace":trace, "tail":tail,
            "events":{"state_overflow":overflows,"rail":rails,"accumulator_overflow":mac_overflows},
            "response":response, "peak_gain_error":peak}
    if do_census:
        report["census"] = census(codes,sf,cf,rounding,overflow,acc_fmt)
    return report
