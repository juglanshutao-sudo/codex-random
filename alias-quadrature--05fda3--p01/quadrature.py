"""Node-sampled quadrature and independent finite-spectrum checks, one period."""
from dataclasses import dataclass
from fractions import Fraction
from math import cos, fsum, isfinite, sin, tau
from random import Random


def finite(value, label):
    if type(value) not in (float, int) or abs(value) > 1e12 or not isfinite(value):
        raise ValueError(f"{label} 应为绝对值不超过 1e12 的有限数")
    return float(value)


@dataclass(frozen=True)
class Signal:
    constant: float
    terms: tuple

    @classmethod
    def from_record(cls, record):
        if not isinstance(record, dict) or set(record) != {"constant", "terms"}:
            raise ValueError("信号需包含 constant 和 terms 两个字段")
        const = finite(record["constant"], "constant")
        terms = record["terms"]
        if not isinstance(terms, list) or len(terms) > 128:
            raise ValueError("terms 应为至多 128 项的列表")
        out = []
        used = set()
        for term in terms:
            if not isinstance(term, list) or len(term) != 3:
                raise ValueError("每项格式为 [正整数频率, 余弦系数, 正弦系数]")
            k, a, b = term
            if type(k) != int or not 1 <= k <= 65536 or k in used:
                raise ValueError("频率应为 1..65536 内互异的整数")
            used.add(k)
            out.append((k, finite(a, "余弦系数"), finite(b, "正弦系数")))
        return cls(const, tuple(out))

    def at(self, x):
        numerator, denominator = x.as_integer_ratio()
        return fsum([self.constant] + [harmonic(k * numerator, denominator, a, b)
                                       for k, a, b in self.terms])

    def oracle(self, m, shift):
        numerator, denominator = shift.as_integer_ratio()
        return fsum([self.constant] + [harmonic((k // m) * numerator, denominator, a, b)
                                       for k, a, b in self.terms if k % m == 0])


def harmonic(numerator, denominator, a, b):
    """Reduce exact grid phase to the nearest cardinal angle before libm."""
    quadrant, offset = divmod(4 * numerator, denominator)
    if 2 * offset > denominator:
        quadrant += 1
        offset -= denominator
    theta = (tau / 4) * (offset / denominator)
    c, s = cos(theta), sin(theta)
    return (a*c + b*s, -a*s + b*c, -a*c - b*s, a*s - b*c)[quadrant % 4]


def blind_signal(n, shifts):
    """Fourier coefficients of product(1-cos(2*pi*(m*x-shift))), unit mean."""
    check_inputs(n, 0, 0, shifts)
    m = n // 2
    coefficients = {0: 1 + 0j}
    for shift in shifts:
        angle = tau * shift
        first = -complex(cos(angle), -sin(angle)) / 2
        following = {}
        for k, coefficient in coefficients.items():
            for step, factor in ((-1, first.conjugate()), (0, 1), (1, first)):
                following[k+step] = following.get(k+step, 0) + coefficient * factor
        coefficients = following
    average = coefficients[0].real
    terms = [[k*m, 2*c.real/average, -2*c.imag/average]
             for k, c in sorted(coefficients.items()) if k > 0]
    return {"constant": 1.0, "terms": terms}


@dataclass(frozen=True)
class Result:
    method: str
    nodes: tuple
    shifts: tuple
    means: tuple
    estimate: float
    diagnostic: float
    error: float
    accepted: bool
    wrong: bool
    calls: int
    oracle_delta: float


def check_inputs(n, tolerance, error_limit, shifts):
    if type(n) != int or n % 2 or not 2 <= n <= 4096:
        raise ValueError("N 应为 2..4096 的偶数")
    for value, label in [(tolerance, "诊断容差"), (error_limit, "误差阈值")]:
        if finite(value, label) < 0:
            raise ValueError(f"{label} 应当非负")
    if shifts is not None:
        if len(shifts) != 4 or any(not 0 <= finite(s, "偏移") < 1 for s in shifts):
            raise ValueError("自定义平移组应含四个 [0,1) 内的偏移")


def finish(signal, method, grids, means, estimate, calls, tolerance, error_limit):
    diagnostic = max(means) - min(means)
    error = abs(estimate - signal.constant)
    oracle_delta = max(abs(y - signal.oracle(m, s)) for (m, s), y in zip(grids, means))
    return Result(method, tuple(m for m, _ in grids), tuple(s for _, s in grids),
                  tuple(means), estimate, diagnostic, error, diagnostic <= tolerance,
                  error > error_limit, calls, oracle_delta)


def compare(signal, n, rng, tolerance=0.01, error_limit=0.01, shifts=None):
    check_inputs(n, tolerance, error_limit, shifts)
    fine = [signal.at(Fraction(j, 2 * n)) for j in range(2 * n)]
    means = (fsum(fine[::2]) / n, fsum(fine) / (2 * n))
    results = [finish(signal, "nested", [(n, 0), (2 * n, 0)], means, means[-1],
                      len(fine), tolerance, error_limit)]
    groups = [("fixed", (0, 0.25, 0.5, 0.75)),
              ("random", tuple(rng.random() for _ in range(4)))]
    if shifts is not None:
        groups.append(("custom", shifts))
    m = n // 2
    for method, offsets in groups:
        grids = [(m, s) for s in offsets]
        means = []
        calls = 0
        for _, s in grids:
            offset = Fraction(s)
            values = [signal.at((j + offset) / m) for j in range(m)]
            means.append(fsum(values) / m)
            calls += len(values)
        results.append(finish(signal, method, grids, means, fsum(means) / 4, calls,
                              tolerance, error_limit))
    return results


def cases(seed=58411):
    """Locked design; independent RNG per case for four shifted grids."""
    n = 32
    rng = Random(seed)
    for group, family in enumerate(("low", "resonant", "mixed")):
        for i in range(64):
            constant = rng.uniform(-1, 1)
            if family == "resonant":
                k = rng.choice((2 * n, 4 * n, 6 * n))
                a = rng.choice((-1, 1)) * rng.uniform(0.3, 1.0)
                terms = [(k, a, rng.uniform(-0.7, 0.7))]
            else:
                if family == "low":
                    frequencies = rng.sample(range(1, n // 2), 3)
                else:
                    frequencies = [rng.randrange(1, n // 2), 2 * n, n // 2,
                                   n if i % 2 == 0 else 4 * n]
                terms = [(k, rng.uniform(-1, 1), rng.uniform(-1, 1))
                         for k in frequencies]
            signal = Signal(constant, tuple(terms))
            yield family, i, signal, seed * 1000 + 64 * group + i
