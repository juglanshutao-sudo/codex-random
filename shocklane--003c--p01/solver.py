"""One-dimensional finite-volume update for normalized LWR traffic density."""

from math import fsum, isfinite


SCHEMES = ("godunov", "classical_lf", "fixed_rusanov")


def physical_flux(density):
    return density * (1.0 - density)


def exact_shock(n, left, right, time, origin=0.0):
    """Project a constant or increasing Riemann jump onto cells in [-1,1]."""
    if not 0 <= left <= right <= 1 or n < 1 or time < 0:
        raise ValueError("require 0 <= left <= right <= 1, n >= 1 and time >= 0")
    front = (origin + (1.0 - left - right) * time + 1.0) * (n / 2.0)
    return [right + (left - right) * min(1.0, max(0.0, front - i)) for i in range(n)]


def godunov(a, b):
    # For this concave diagram the Godunov flux is min(demand(a), supply(b)).
    demand = physical_flux(a) if a < 0.5 else 0.25
    supply = physical_flux(b) if b > 0.5 else 0.25
    return min(demand, supply)


def step(density, left, right, courant, scheme):
    """Return new averages and both physical boundary numerical fluxes."""
    if not 0 < courant <= 1:
        raise ValueError("dt/dx must be in (0,1] for the normalized speed bound")
    extended = [left, *density, right]
    if scheme == "classical_lf" and not isfinite(1.0 / courant):
        # Multiplying a jump by an overflowing reciprocal produces NaN even
        # for a constant state. Average neighbours in the original LF stencil.
        updated = [(a + b) / 2 - courant * ((physical_flux(b) - physical_flux(a)) / 2)
                   for a, b in zip(extended, extended[2:])]
        def boundary(a, b):
            value = (physical_flux(a) + physical_flux(b)) / 2 - ((b - a) / 2) / courant
            if not isfinite(value):
                raise ValueError("classical LF boundary flux exceeds floating-point range")
            return value
        return updated, boundary(left, extended[1]), boundary(extended[-2], right)
    interfaces = zip(extended, extended[1:])
    if scheme == "godunov":
        flux = [godunov(a, b) for a, b in interfaces]
    elif scheme in ("classical_lf", "fixed_rusanov"):
        speed = 1.0 / courant if scheme == "classical_lf" else 1.0
        flux = [(physical_flux(a) + physical_flux(b) - speed * (b - a)) / 2
                for a, b in interfaces]
    else:
        raise ValueError(f"unknown scheme {scheme}")
    updated = [u - courant * (fout - fin) for u, fin, fout in zip(density, flux, flux[1:])]
    return updated, flux[0], flux[-1]


def l1_error(density, reference, dx):
    return dx * fsum(abs(u - expected) for u, expected in zip(density, reference))


def pilot():
    n = 100
    dx = 2 / n
    left, right = 0.25, 0.75
    initial = exact_shock(n, left, right, 0)
    print("epsilon,scheme,courant,normalized_first_error")
    for epsilon in (0.5, 0.1, 0.01, 0.001):
        courant = epsilon / 2
        for scheme in SCHEMES:
            density, _, _ = step(initial, left, right, courant, scheme)
            error = l1_error(density, initial, dx) / (dx * (right - left))
            print(f"{epsilon},{scheme},{courant},{error:.15g}")


if __name__ == "__main__":
    pilot()
