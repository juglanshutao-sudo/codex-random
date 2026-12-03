"""Dixon–Coles low-score adjustment with known Poisson marginal means."""
import math
from dataclasses import dataclass, field

RATES = ((.80, .75), (1.00, 1.20), (1.20, .85), (1.35, 1.40),
         (1.55, 1.10), (1.70, 1.55), (1.95, 1.05), (2.10, 1.70))
CELLS = ((0, 0), (0, 1), (1, 0), (1, 1))


@dataclass(frozen=True)
class Fixture:
    home: float
    away: float
    base: tuple = field(init=False)
    coefficients: tuple = field(init=False)
    draw: float = field(init=False)

    def __post_init__(self):
        if not all(math.isfinite(x) and x > 0 for x in (self.home, self.away)):
            raise ValueError("goal means must be positive and finite")
        h, a = self.home, self.away
        p00 = math.exp(-h-a)
        base = (p00, a*p00, h*p00, h*a*p00)
        object.__setattr__(self, "base", base)
        object.__setattr__(self, "coefficients", (-h*a, h, a, -1.0))
        # The diagonal series decreases geometrically once its ratio drops below 1.
        term, total, k = p00, p00, 0
        while True:
            k += 1
            ratio = h*a/(k*k)
            term *= ratio
            total += term
            if ratio < 1 and term*ratio/(1-ratio) < 1e-16:
                break
        object.__setattr__(self, "draw", total)

    def low_probabilities(self, rho):
        values = tuple(p*(1+c*rho) for p, c in zip(self.base, self.coefficients))
        if not all(math.isfinite(v) and v >= 0 for v in values):
            raise ValueError("rho gives an invalid low-score probability")
        return values

    def draw_probability(self, rho):
        return self.draw - 2*self.base[3]*rho


FIXTURES = tuple(Fixture(*pair) for pair in RATES)


def poisson(rng, mean):
    # Product-of-uniforms method for the small rates in the registered schedule.
    threshold, product, count = math.exp(-mean), rng.random(), 0
    while product > threshold:
        count += 1
        product *= rng.random()
    return count


def sampler(fixture, rho):
    """Unbounded independent scores with low-block pairs conditionally redrawn."""
    probs = fixture.low_probabilities(rho)
    block = sum(probs)
    cuts = tuple(sum(probs[:i])/block for i in (1, 2, 3))
    def draw(rng):
        home, away = poisson(rng, fixture.home), poisson(rng, fixture.away)
        if home <= 1 and away <= 1:
            point = rng.random()
            for i, limit in enumerate(cuts):
                if point < limit:
                    return CELLS[i]
            return CELLS[3]
        return home, away
    return draw


def expected_gain_line(fitted_rho):
    """E_true log(p_fit / p_base) = intercept + slope * true_rho."""
    intercept, slope = [], []
    for fixture in FIXTURES:
        for prob, coef in zip(fixture.base, fixture.coefficients):
            log_ratio = math.log1p(coef*fitted_rho)
            intercept.append(prob*log_ratio)
            slope.append(prob*coef*log_ratio)
    return math.fsum(intercept)/len(FIXTURES), math.fsum(slope)/len(FIXTURES)


def feasible_interval():
    coefficients = [c for f in FIXTURES for c in f.coefficients]
    return max(-1/c for c in coefficients if c > 0), min(-1/c for c in coefficients if c < 0)


def fit(low_counts, inset=1e-10):
    """Maximize the concave low-cell log likelihood using its monotone score."""
    terms = [(n, c) for counts, fixture in zip(low_counts, FIXTURES)
             for n, c in zip(counts, fixture.coefficients) if n]
    if not terms:
        return 0.0  # All rho tie when no low pair occurs.
    lower, upper = feasible_interval()
    # Keep all possible held-out probabilities positive, including at constrained optima.
    if not math.isfinite(inset) or not (lower < lower+inset < upper-inset < upper):
        raise ValueError("inset must give a nonempty representable interior interval")
    lower += inset
    upper -= inset
    def derivative(rho):
        return math.fsum(n*c/(1+c*rho) for n,c in terms)
    if derivative(lower) <= 0:
        return lower
    if derivative(upper) >= 0:
        return upper
    for _ in range(55):
        mid = (lower+upper)/2
        if derivative(mid) > 0:
            lower = mid
        else:
            upper = mid
    return (lower+upper)/2
