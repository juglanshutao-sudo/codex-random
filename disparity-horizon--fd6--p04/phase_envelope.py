"""Coverage over all lattice phases for symmetric inversion under N(0, 1) error."""
from fractions import Fraction
from math import erf, isfinite, sqrt
from statistics import NormalDist

Z = Fraction(NormalDist().inv_cdf(.975))


def bounds(step, method):
    """Analytic infimum and maximum. Input step is in units of the known noise SD."""
    if not isfinite(step) or step <= 0:
        raise ValueError("step / sigma must be finite and positive")
    if method not in ("inverse", "expanded"):
        raise ValueError("phase bounds apply to inverse and expanded methods")
    # Work in the exact rational values of the input binary64 numbers. In
    # particular, an integer bin count at h=2*z must preserve the closed endpoint.
    h = Fraction(step)
    radius = Z + (h/2 if method == "expanded" else 0)
    length_in_cells = 2 * radius / h
    n = int(length_in_cells)
    remainder = length_in_cells - n
    displacement = (1 - remainder) * h / 2
    half_short = n * h / 2
    half_long = (n + 1) * h / 2
    # The shortest accepted block is least probable at its supremal displacement
    # from zero. Convert endpoints only after subtracting the displacements.
    if n:
        left = float(half_short - displacement)
        right = float(half_short + displacement)
        minimum = (erf(left/sqrt(2)) + erf(right/sqrt(2))) / 2
        low_phase = (Fraction(0) if n%2 else Fraction(1, 2)) + (1-remainder)/2
        low_phase %= 1
    else:
        minimum = 0.0
        low_phase = Fraction(1,2)
    maximum = erf(float(half_long)/sqrt(2))
    return dict(step_over_sigma=float(step), method=method, coverage_infimum=minimum,
                coverage_maximum=maximum, lower_attained=(n==0),
                lower_phase=float(low_phase), lower_phase_side="at" if n==0 else "from_below_mod_1",
                upper_phase=0.0 if n%2==0 else .5,
                zero_coverage_phase_fraction=float(1-length_in_cells) if n==0 else 0.)
