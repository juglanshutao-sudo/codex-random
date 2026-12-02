"""Independent x-domain quadrature of exported arc stations and load moment."""
from math import ceil, cosh, fsum, hypot, sinh


# Positive half of the standard eight-point Gauss–Legendre rule on [-1, 1].
RULE = ((.1834346424956498, .3626837833783620),
        (.5255324099163290, .3137066458778873),
        (.7966664774136267, .2223810344533745),
        (.9602898564975363, .1012285362903763))


def integrate(x0, x1, width, left_parameter, p):
    count = max(1, ceil(abs(2*p*(x1-x0)/width)))
    step = (x1-x0)/count
    arc, rise, first_moment = [], [], []
    for i in range(count):
        midpoint = x0+(i+.5)*step
        for node, weight in RULE:
            for sign in (-1, 1):
                x = midpoint + sign*node*step/2
                u = left_parameter + 2*p*(x/width)
                factor = weight*step/2
                ds = factor*cosh(u)
                arc.append(ds)
                rise.append(factor*sinh(u))
                first_moment.append(x*ds)
    return fsum(arc), fsum(rise), fsum(first_moment)


def audit(curve, marks, supports):
    left, yl, width, rise, target, w = map(float, (
        curve.x_left, curve.y_left, curve.width, curve.rise, curve.length, curve.weight))
    p, u0 = float(curve.p), float(curve.q-curve.p)
    previous = s = y = moment = 0.
    max_s_error = max_y_error = max_tension_error = 0.
    increasing = True
    for i, mark in enumerate(marks):
        x = mark.x_m-left
        if i:
            increasing &= x > previous
        ds, dy, dm = integrate(previous, x, width, u0, p)
        s += ds
        y += dy
        moment += dm
        max_s_error = max(max_s_error, abs(s-mark.s_m))
        max_y_error = max(max_y_error, abs(y-(mark.y_m-yl)))
        tangent = sinh(u0+2*p*(x/width))
        tx = float(curve.weight*curve.a)
        max_tension_error = max(max_tension_error, abs(mark.tangent_y_N-tx*tangent),
                                abs(mark.tangent_x_N-tx), abs(mark.tension_N-hypot(tx, tx*tangent)))
        previous = x
    a, b = supports
    fx = fsum((a['rx_N'], b['rx_N']))
    fy = fsum((a['ry_N'], b['ry_N'], -w*target))
    torque = fsum((width*b['ry_N'], -rise*b['rx_N'], -w*moment))
    length_tol = 2e-10*target
    force_tol = 2e-10*max(a['tension_N'], b['tension_N'], w*target)
    moment_tol = 2e-10*max(abs(width*b['ry_N']), abs(rise*b['rx_N']), w*target*width)
    endpoint_error = max(abs(previous-width), abs(y-rise), abs(marks[0].x_m-left),
                         abs(marks[0].y_m-yl), abs(s-target))
    return dict(passed=bool(increasing and max(max_s_error,max_y_error,endpoint_error)<=length_tol
                            and max(abs(fx),abs(fy),max_tension_error)<=force_tol
                            and abs(torque)<=moment_tol),
                stations_increasing=increasing, integrated_length_m=s, integrated_rise_m=y,
                max_mark_arc_error_m=max_s_error, max_mark_y_error_m=max_y_error,
                endpoint_error_m=endpoint_error, max_mark_force_error_N=max_tension_error,
                force_x_N=fx, force_y_N=fy, moment_about_left_Nm=torque,
                tolerances=dict(length_m=length_tol, force_N=force_tol, moment_Nm=moment_tol))
