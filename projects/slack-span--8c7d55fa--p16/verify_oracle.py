"""Check against a second equilibrium solver using arc-domain force shooting."""
import csv
import math
import sys

from scipy.integrate import quad
from scipy.optimize import root

from catenary import Span, solve


def integrate(h, v, fraction):
    # h and v are scaled by w*L. Section force is (h, v+t) by force balance.
    def xprime(t):
        return h/math.hypot(h, v+t)

    def yprime(t):
        return (v+t)/math.hypot(h, v+t)

    return tuple(quad(f, 0, fraction, epsabs=2e-13, epsrel=2e-13)[0]
                 for f in (xprime, yprime))


def run(case, width, rise, length, weight):
    def mismatch(unknown):
        log_h, v = unknown
        x, y = integrate(math.exp(log_h), v, 1)
        return x-width/length, y-rise/length

    shot = root(mismatch, (0., rise/length-.5), tol=1e-11)
    if not shot.success:
        raise RuntimeError(shot.message)
    h, v = math.exp(shot.x[0]), shot.x[1]
    curve = solve(Span(0, 0, width, rise, length, weight))
    coordinate_error = tension_error = 0.
    for m in curve.marks(20):
        t = m.s_m/length
        x, y = integrate(h, v, t)
        coordinate_error = max(coordinate_error, abs(m.x_m-x*length), abs(m.y_m-y*length))
        tension_error = max(tension_error, abs(m.tension_N-weight*length*math.hypot(h,v+t)))
    supports = curve.supports()
    reaction_error = max(abs(supports[0]['rx_N']+weight*length*h),
                         abs(supports[0]['ry_N']+weight*length*v),
                         abs(supports[1]['rx_N']-weight*length*h),
                         abs(supports[1]['ry_N']-weight*length*(v+1)))
    passed = (coordinate_error <= 5e-9*length and
              max(tension_error,reaction_error) <= 5e-9*weight*length)
    return (case, width, rise, length, weight, shot.nfev, coordinate_error,
            tension_error,reaction_error,passed)


if __name__ == '__main__':
    cases = [('lab',2.4,.65,2.7,1.96), ('level',2,0,3,3),
             ('monotone_rising',1,1.5,1.82,1.96), ('monotone_falling',1,-1.5,1.82,1.96),
             ('deep',1,.2,6,2), ('small_scale',.02,-.007,.023,1.15),
             ('long_span',200,12,201,2.8)]
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(('case','width_m','rise_m','length_m','weight_N_per_m','evaluations',
                     'max_coordinate_error_m','max_tension_error_N','max_reaction_error_N','pass'))
    rows = [run(*case) for case in cases]
    writer.writerows(rows)
    sys.exit(0 if all(row[-1] for row in rows) else 1)
