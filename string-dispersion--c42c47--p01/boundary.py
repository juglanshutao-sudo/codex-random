"""Independent boundary experiments and exhaustive grid selection."""
import math
import numpy as np
from scipy.linalg import eigvalsh_tridiagonal
from scipy.optimize import brentq
from string_modes import check_resolution, make_mesh, solve, validate_nodes


def grid(n, family, amplitude):
    if not math.isfinite(amplitude) or abs(amplitude) >= 1:
        raise ValueError("amplitude requires |amplitude| < 1")
    if family == "smooth":
        t = make_mesh(n)
        x = t + amplitude * np.sin(2*np.pi*t)/(2*np.pi)
        x[-1] = 1.
        return validate_nodes(x)
    if family == "uniform" and amplitude != 0:
        raise ValueError("uniform grid requires amplitude zero")
    if family not in {"uniform", "alternating"}:
        raise ValueError("unknown grid family")
    return make_mesh(n, epsilon=amplitude)


def reference_lambda(nodes, weight, mode):
    """Zero of the m-th ordered eigenvalue of the symmetric tridiagonal K−λB."""
    h = np.diff(nodes)
    dK = 1/h[:-1] + 1/h[1:]
    oK = -1/h[1:-1]
    dB = (.5 - weight/6)*(h[:-1]+h[1:])
    oB = weight*h[1:-1]/6

    def crossing(value):
        return eigvalsh_tridiagonal(dK-value*dB, oK-value*oB, select="i",
                                    select_range=(mode-1,mode-1))[0]

    upper = (mode*np.pi/nodes[-1])**2
    while crossing(upper) > 0:
        upper *= 2
    return brentq(crossing, 0., upper, xtol=1e-13)


def periodic_ratios(n, amplitude, weight):
    """All finite fixed-end frequencies from two-span recurrence, even N."""
    if n < 2 or n % 2:
        raise ValueError("two-span formula requires even N")
    u, v = 1+amplitude, 1-amplitude
    p, q = 1/u, 1/v
    b, d = weight*u/6, weight*v/6
    mode = np.arange(1,n)
    j = np.arange(1,n//2)
    s2 = np.sin(j*np.pi/n)**2
    c2 = (u+v)*(.5-weight/3) + 4*s2*b*d
    c1 = -2*(p+q) + 4*s2*(p*d+q*b)
    c0 = 4*s2*p*q
    # Use conjugate form for small lower roots to avoid cancellation.
    large_numerator = -c1 + np.sqrt(np.maximum(0., c1*c1-4*c2*c0))
    low = 2*c0/large_numerator
    high = large_numerator/(2*c2)
    center = (p+q)/((u+v)*(.5-weight/6))
    return n*np.sqrt(np.r_[low, center, high[::-1]])/(mode*np.pi)


def select_grid(family, amplitude, weight, through, last, tolerance_pct):
    if not 1 <= through < last <= 512:
        raise ValueError("require 1 <= through-mode < max-elements <= 512")
    if not math.isfinite(tolerance_pct) or tolerance_pct <= 0:
        raise ValueError("maximum error percent must be finite and positive")
    if not math.isfinite(weight) or not 0 <= weight <= 1:
        raise ValueError("consistent weight must lie in [0,1]")
    grid(2, family, amplitude)  # Validate the family even when no candidate size fits.
    trial = []
    by_mode = []
    for n in range(through+1,last+1):
        if family == "alternating" and amplitude and n % 2:
            continue
        x = grid(n,family,amplitude)
        indicator = check_resolution(x)
        spec = solve(x,1.,weight)
        err = spec.error[:through]
        worst = int(np.argmax(np.abs(err)))
        worst_pct = abs(err[worst])*100.
        margin_pct = 100*indicator*(1+abs(err[worst]))
        verdict = "fail" if worst_pct > tolerance_pct + margin_pct else "pass"
        if abs(worst_pct-tolerance_pct) <= margin_pct:
            verdict = "indeterminate"
        trial.append(dict(elements=n, worst_mode=worst+1, max_abs_error_pct=worst_pct,
                          numerical_margin_pct=margin_pct, verdict=verdict))
        if verdict != "fail":
            by_mode = [dict(elements=n, mode=i+1, exact_Hz=spec.exact[i], fem_Hz=spec.fe[i],
                            signed_error_pct=100*err[i]) for i in range(through)]
            break
    return trial, by_mode
