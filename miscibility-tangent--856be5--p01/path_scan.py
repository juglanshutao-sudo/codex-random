"""Trace a fixed-composition equilibrium cooling path in interaction strength."""
import argparse
import csv
import math
import sys
from thermo import Hull, validate


def path(x, start, stop, steps, nodes):
    validate(start, nodes, x)
    validate(stop, nodes)
    if not 0 < x < 1 or not 2 <= steps <= 501 or stop <= start:
        raise ValueError("require 0<x<1, increasing chi and 2..501 steps")
    m = 1 - 2*x
    if m == 0:
        transition = 2.0
    elif abs(m) < 0.5:
        transition = 2 * math.atanh(m) / m
    else:
        transition = (math.log1p(-x) - math.log(x)) / m
    spinodal = 2/(1-m*m) if abs(m) < 0.5 else 1/(2*x*(1-x))
    if not math.isfinite(spinodal):
        raise ValueError("local-instability threshold exceeds the numerical range")
    samples = {start + i*(stop-start)/(steps-1) for i in range(steps)}
    samples.update(v for v in (transition, spinodal) if start <= v <= stop)
    for chi in sorted(samples):
        model = Hull(chi, nodes)
        rec = model.bulk(x)
        phase = rec['continuous']
        yield dict(chi=chi, bulk=x, coexistence_onset=transition, local_instability=spinodal,
                   phases=phase['phases'], composition_a=phase['x_left'],
                   composition_b=phase['x_right'], fraction_b=phase['fraction_right'],
                   grid_phases=rec['grid']['phases'], gain=phase['gain'],
                   mass_residual=phase['mass_residual'])


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bulk', type=float, required=True)
    p.add_argument('--start', type=float, default=1.8)
    p.add_argument('--stop', type=float, default=3.8)
    p.add_argument('--steps', type=int, default=21)
    p.add_argument('--nodes', type=int, default=101)
    a = p.parse_args()
    try:
        rows = list(path(a.bulk,a.start,a.stop,a.steps,a.nodes))
    except ValueError as e:
        p.error(str(e))
    writer = csv.DictWriter(sys.stdout,fieldnames=rows[0],lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
