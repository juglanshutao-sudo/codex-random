"""Zero-endpoint heat conduction on a unit rod. No external dependencies."""
import argparse
import csv
import math
import sys


def make_step(method, n, r):
    if method not in ("FE", "BE") or n < 2 or not math.isfinite(r) or r <= 0:
        raise ValueError("require FE or BE, N >= 2, and finite positive r")
    if method == "FE":
        def advance(u):
            v = [0.0] * (n+1)
            for i in range(1, n):
                v[i] = u[i] + r * (u[i-1] - 2*u[i] + u[i+1])
                if not math.isfinite(v[i]):
                    raise ArithmeticError("numerical state exceeded floating-point range")
            return v
        return advance

    # Store reciprocal pivots. Sub- and superdiagonal coefficients are both -r.
    inv = [0.0] * n
    for i in range(1, n):
        inv[i] = 1 / (1 + 2*r - r*r*inv[i-1])

    def advance(u):
        # The caller gives ownership of the state to the stepper.
        for i in range(1, n):
            u[i] = (u[i] + r*u[i-1]) * inv[i]
        for i in range(n-1, 0, -1):
            u[i] += r*inv[i]*u[i+1]
            if not math.isfinite(u[i]):
                raise ArithmeticError("numerical state exceeded floating-point range")
        return u
    return advance


def shape(n, k):
    if not 1 <= k < n:
        raise ValueError("mode must be between 1 and N-1")
    return [0.0] + [math.sin(math.pi*k*i/n) for i in range(1, n)] + [0.0]


def laplace_rate(n, k):
    return 4*(n*math.sin(math.pi*k/(2*n)))**2


def factor(method, n, r, k):
    z = r*laplace_rate(n, k)/(n*n)
    return 1 - z if method == "FE" else 1/(1 + z)


def state(n, modes, t, spatial=False):
    u = [0.0] * (n+1)
    for k, weight in modes:
        rate = laplace_rate(n, k) if spatial else (k*math.pi)**2
        amplitude = weight * math.exp(-rate*t)
        for i, value in enumerate(shape(n, k)):
            u[i] += value * amplitude
    return u


def norm(u):
    return math.hypot(*u)


def difference(x, y):
    return norm([a-b for a, b in zip(x, y)])


def simulate(method, n, steps, t, modes):
    if n < 2 or steps < 1 or not math.isfinite(t) or t <= 0:
        raise ValueError("require N >= 2, positive step count and finite positive end time")
    r = t*n*n/steps
    advance = make_step(method, n, r)
    initial = state(n, modes, 0.0)
    u = initial.copy()
    for _ in range(steps):
        u = advance(u)
    return initial, u, state(n, modes, t), state(n, modes, t, True)


def measure(method, n, r, k):
    u = shape(n, k)
    y = make_step(method, n, r)(u.copy())
    return math.fsum(a*b for a, b in zip(y, u)) / math.fsum(a*a for a in u)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--method", choices=["FE", "BE"], default="FE")
    parser.add_argument("--cells", type=int, default=64)
    parser.add_argument("--steps", type=int, default=128)
    parser.add_argument("--time", type=float, default=1/64)
    parser.add_argument("--mode", type=int, default=3)
    args = parser.parse_args()
    try:
        arrays = simulate(args.method, args.cells, args.steps, args.time, [(args.mode, 1.0)])
    except (ValueError, ArithmeticError) as exc:
        parser.error(str(exc))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["x", "initial", "simulation", "exact_pde", "exact_semidiscrete"])
    for i, values in enumerate(zip(*arrays)):
        writer.writerow([i/args.cells, *values])


if __name__ == "__main__":
    main()
