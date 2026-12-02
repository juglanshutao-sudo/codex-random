"""Curvature controls and exact additive-noise witnesses on sampled stencils."""
import csv
from fractions import Fraction as F
from pathlib import Path

from stencil import weights


def polynomial_controls():
    for j in (4, 5, 6):
        h = F(1, 2**j)
        xs = [-h, F(0), 2*h]
        quad = weights(xs, F(0))
        for k in (2,3,4):
            chord = (xs[2]**k-xs[0]**k)/(3*h)
            interp = sum(q*x**k for q,x in zip(quad,xs))
            assert chord == {2:h, 3:3*h*h, 4:5*h**3}[k]
            assert interp == {2:0, 3:2*h*h, 4:2*h**3}[k]
            yield dict(j=j,power=k,chord=str(chord),quadratic=str(interp))


def noise_control(trials, epsilon):
    """Test the linear data map. Both stored signal and displacements are exact."""
    for raw in trials:
        if raw["status"] != "ok":
            continue
        xs = [F(float(raw[k])) for k in ("x0","x1","x2")]
        if raw["method"] == "quadratic":
            ws = weights(xs, xs[1])
        else:
            t = 1/(xs[-1]-xs[0])
            ws = [-t,F(0),t]
        # Choose the direction that adds to the observed clean error.
        direction = 1 if float(raw["total_signed"]) >= 0 else -1
        shifts = [direction * epsilon * ((w>0)-(w<0)) for w in ws]
        realized = sum(w*d for w,d in zip(ws,shifts))
        bound = epsilon*sum(map(abs,ws))
        assert abs(realized) == bound
        yield dict(function=raw["function"], method=raw["method"], left=raw["left"],
                   right=raw["right"], j=raw["j"], epsilon=str(epsilon),
                   delta0=str(shifts[0]), delta1=str(shifts[1]), delta2=str(shifts[2]),
                   exact_shift=str(realized), bound=float(bound),
                   clean_error=float(raw["total_abs_error"]),
                   linear_envelope=float(raw["total_abs_error"])+float(bound))


def write_csv(path, iterable):
    rows = iter(iterable)
    first = next(rows)
    with Path(path).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(first))
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(rows)
