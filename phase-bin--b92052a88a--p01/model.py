"""Population moments for a nearest-grid instrument. Distances use true SD units."""
import math

TAIL_Z = 12.0
ROOT_THREE = math.sqrt(3)
ROOT_TWO = math.sqrt(2)
INV_ROOT_TAU = 1 / math.sqrt(math.tau)


def pdf(z):
    return INV_ROOT_TAU * math.exp(-0.5 * z * z)


def normal_mass(lo, hi):
    # Subtract small survival probabilities on the positive half-axis.
    if lo >= 0:
        return 0.5 * (math.erfc(lo / ROOT_TWO) - math.erfc(hi / ROOT_TWO))
    return 0.5 * (math.erfc(-hi / ROOT_TWO) - math.erfc(-lo / ROOT_TWO))


def components(shape, width):
    if shape == "gaussian":
        return [(0.0, 1.0, 1.0)]
    if shape == "mixture":
        mu = math.sqrt(1 - width * width)
        return [(-mu, width, 0.5), (mu, width, 0.5)]
    return []


def gaussian_cell(q, h, mu, sd):
    lo, hi = (q - h / 2 - mu) / sd, (q + h / 2 - mu) / sd
    p = normal_mass(lo, hi)
    # Integrals of z, z² under the standard normal density on [lo, hi].
    a, b = pdf(lo), pdf(hi)
    z1, z2 = a - b, p + lo * a - hi * b
    u1, u2 = sd * z1, sd * sd * z2
    d = q - mu
    e1 = d * p - u1
    return p, mu * p + u1, e1, d*d*p - 2*d*u1 + u2, mu*e1 + d*u1 - u2


def uniform_cell(q, h):
    left, right = max(-ROOT_THREE, q-h/2), min(ROOT_THREE, q+h/2)
    if right <= left:
        return (0.0,) * 5
    w, centre = right-left, (left+right)/2
    p = w / (2 * ROOT_THREE)
    v, d = w*w/12, q-centre
    return p, p*centre, p*d, p*(d*d+v), p*(centre*d-v)


def tail_bounds(parts, h):
    """Bounds on omitted probability and its effect on Var(Q)."""
    if not parts:
        return 0.0, 0.0
    t = TAIL_Z
    p = math.erfc(t / ROOT_TWO)
    z1, z2 = 2*pdf(t), p + 2*t*pdf(t)
    # |Q| <= |mu| + sd |Z| + h/2. All omitted bins are outside ±t SD
    # of each component. Bound their absolute first and second moments.
    b1 = b2 = 0.0
    for mu, sd, weight in parts:
        c = abs(mu) + h/2
        b1 += weight * (c*p + sd*z1)
        b2 += weight * (c*c*p + 2*c*sd*z1 + sd*sd*z2)
    # The ledger uses its own conditional mean. The full central moment
    # equals the ledger moment plus the omitted central moment and the
    # retained mass times the squared displacement of the two means.
    # |E Q| <= h/2, retained mass >= 1-p.
    tail_central = b2 + h*b1 + (h/2)**2*p
    mean_shift = (b1 + p*h/2)**2 / (1-p)
    return p, tail_central + mean_shift


def validate_case(shape, h, phase, width):
    if shape not in ("gaussian", "uniform", "mixture"):
        raise ValueError("shape must be gaussian, uniform or mixture")
    for label, value, low, high in [("step", h, 0.03, 12), ("phase", phase, 0, 1),
                                    ("width", width, 0.02, 1)]:
        if type(value) not in (float, int) or not low <= value <= high or not math.isfinite(value):
            raise ValueError(f"{label} must be a finite number in [{low}, {high}]")


def analyze(shape, h, phase, width=0.15):
    validate_case(shape, h, phase, width)
    phase = phase % 1
    parts = components(shape, width)
    extent = max((abs(mu)+TAIL_Z*sd for mu, sd, _ in parts), default=ROOT_THREE)
    first = math.floor(-extent/h-phase+0.5)
    last = math.ceil(extent/h-phase+0.5)
    cells = []
    for k in range(first, last+1):
        q = (k+phase)*h
        if parts:
            vals = [tuple(weight * x for x in gaussian_cell(q, h, mu, sd))
                    for mu, sd, weight in parts]
            p, x1, e1, e2, xe = map(math.fsum, zip(*vals))
        else:
            p, x1, e1, e2, xe = uniform_cell(q, h)
        if p > 0:
            cells.append(dict(k=k, left=q-h/2, right=q+h/2, q=q, mass=p,
                              x1=x1, error1=e1, error2=e2, x_error=xe))
    mass = math.fsum(c["mass"] for c in cells)
    # Translate the points first. A rare adjacent cell can carry a real
    # variance far below an ulp of the uncentred second moment.
    origin = max(cells, key=lambda c: c["mass"])["q"]
    offsets = [(c["q"]-origin, c["mass"]) for c in cells]
    mean_offset = math.fsum(x*p for x, p in offsets) / mass
    raw = math.fsum(p*(x-mean_offset)**2 for x, p in offsets)
    ebar = math.fsum(c["error1"] for c in cells)
    ve = math.fsum(c["error2"] for c in cells) - ebar**2
    cov = math.fsum(c["x_error"] for c in cells)  # E[X]=0
    corrected = raw-h*h/12
    bias = raw-1
    gain = abs(bias)-abs(corrected-1)
    tail_p, tail_v = tail_bounds(parts, h)
    tol = 2*tail_v + 1e-12*(1+h*h)
    winner = "tie" if abs(gain) <= tol else ("corrected" if gain > 0 else "raw")
    summary = dict(shape=shape, step=h, phase=phase, peak_sd=width if shape=="mixture" else None,
                   true_variance=1.0, rounded_variance=raw, corrected_variance=corrected,
                   raw_bias=bias, corrected_bias=corrected-1, abs_bias_gain=gain,
                   winner=winner, corrected_negative=corrected < 0,
                   mass=mass, error_mean=ebar, error_variance=ve, x_error_covariance=cov,
                   balance_residual=bias-(ve+2*cov), omitted_mass_bound=tail_p,
                   omitted_variance_effect_bound=tail_v, decision_tolerance=tol)
    return summary, cells
