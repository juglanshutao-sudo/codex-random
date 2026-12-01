"""Direct kick–drift–kick trajectories. This module has no spectral dependencies."""
from math import copysign, cos, exp, hypot, isfinite, log, sin
from sys import float_info


def kick_drift_kick(x, p, s):
    p -= 0.5*s*x
    x += s*p
    p -= 0.5*s*x
    return x, p


def cycle(x, p, u, w):
    x, p = kick_drift_kick(x, p, u)
    return kick_drift_kick(x, p, w)


def observe(u, w, checkpoints):
    """Record two independent columns using a single shared rescaling."""
    wanted = set(checkpoints)
    a, c, b, d = 1., 0., 0., 1.
    scale = 0.
    peak = log(hypot(a, b, c, d))
    records = {0: (peak, peak)}
    for n in range(1, max(wanted)+1):
        a, c = cycle(a, c, u, w)
        b, d = cycle(b, d, u, w)
        norm = hypot(a, b, c, d)
        if norm > 1e80:
            a, c, b, d = a/norm, c/norm, b/norm, d/norm
            scale += log(norm)
            norm = 1.
        value = scale + log(norm)
        peak = max(peak, value)
        if n in wanted:
            records[n] = value, peak
    return records


def finite_label(records, n):
    a = records[n//2][1] - records[n//4][1]
    b = records[n][1] - records[n//2][1]
    if max(a, b) <= log(1.03):
        return "bounded"
    if max(abs(a-log(2)), abs(b-log(2))) <= .12:
        return "linear"
    if b >= 1 and abs(b-2*a) <= .15*max(1, b):
        return "exponential"
    return "unresolved"


def trajectories(omega, h1, h2, cycles, x0=1., v0=0.):
    """Rows store direction and log scale so even large physical energies are usable."""
    u, w = omega*h1, omega*h2
    initial_p = v0/omega
    initial_scale = max(abs(x0), abs(initial_p))
    if v0 and (not isfinite(initial_p) or abs(initial_p) < float_info.min):
        # Normalize before materializing v/omega when that ratio cannot be
        # represented with full precision in physical coordinates.
        log_x = log(abs(x0)) if x0 else float("-inf")
        log_p = log(abs(v0)) - log(omega)
        log_scale = max(log_x, log_p)
        x = copysign(exp(log_x-log_scale), x0)
        p = copysign(exp(log_p-log_scale), v0)
    elif initial_scale == 0:
        x, p, log_scale = 0., 0., 0.
    else:
        x, p, log_scale = x0/initial_scale, initial_p/initial_scale, log(initial_scale)
    for name, s, t in (("alternate", u, w), ("fixed_mean", (u+w)/2, (u+w)/2),
                       ("fixed_first", u, u), ("fixed_second", w, w), ("continuous", u, w)):
        q, r, scale = x, p, log_scale
        for n in range(cycles+1):
            time = n*((s+t)/omega)
            if name == "continuous":
                angle = n*(s+t)
                q, r = x*cos(angle)+p*sin(angle), p*cos(angle)-x*sin(angle)
            norm = hypot(q, r)
            log_energy = (2*(log(omega)+scale+log(norm))-log(2)) if norm else float("-inf")
            yield {"scheme":name, "cycle":n, "time":time, "x_scaled":q, "p_scaled":r,
                   "log_scale":scale, "log_energy":log_energy}
            if name != "continuous" and n != cycles:
                q, r = cycle(q, r, s, t)
                magnitude = max(abs(q), abs(r))
                if magnitude and (magnitude > 1e80 or magnitude < 1e-80):
                    q, r, scale = q/magnitude, r/magnitude, scale+log(magnitude)
