"""Reproduce the V2 review checks as plain CSV, including independent numerical baselines."""
import csv
from decimal import Decimal, localcontext
import sys

from model import Camera, estimates, simulate, stream_seed, theory


def independent_risk_gap(cam):
    """Subtract two unsimplified Wick risks at 256 digits, independent of the polynomial."""
    with localcontext() as ctx:
        ctx.prec = 256
        m = Decimal(cam.frames-1)
        d, dt, tau, sigma = map(Decimal, (cam.diffusion, cam.interval, cam.exposure, cam.sigma))
        b = d*tau/3-sigma*sigma
        a = 2*d*dt-2*b
        vs = (2*m*a*a+4*(m-1)*b*b)/m**2
        vl = ((m-1)*(a*a+b*b)+2*(m-2)*b*b)/(m-1)**2
        cv = 4*a*b/m
        one = vs/(4*dt**2) + (b/dt)**2
        both = (vs/4+vl+cv)/dt**2
        return float(one-both)


def compare(out):
    writer = csv.writer(out,lineterminator="\n")
    writer.writerow(("check","case","v1","v2","reference"))
    camera = Camera(1,1,.75,.5,9)
    for seed in range(-2,3):
        value = estimates([r[3] for r in simulate(camera,seed)],1)[2]
        old = estimates([r[3] for r in simulate(camera,abs(seed))],1)[2]
        writer.writerow(("signed_track_one",seed,old,value,stream_seed(seed)))
    for d in (0., 1e-15, 1.):
        for sigma in (1e4,1e8,1e12):
            cam = Camera(d,1,1,sigma,3)
            th = theory(cam)
            # Re-evaluate the original floating-point expression, without taking square roots.
            b = d/3-sigma**2
            a = 2*d-2*b
            vs = (4*a*a+4*b*b)/4
            vl = a*a+b*b
            old = (vs/4+b*b)-(vs/4+(vl+2*a*b))
            writer.writerow(("three_frame_gap",f"D={d},sigma={sigma}",old,
                             th["mse_gap_exact"],independent_risk_gap(cam)))


if __name__ == "__main__":
    compare(sys.stdout)
