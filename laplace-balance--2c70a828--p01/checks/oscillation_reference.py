"""Optional independent library controls for the post-review sensitivity study."""
import json

import mpmath as mp


def transform(s):
    return 1 / (1 + s * s)


if __name__ == '__main__':
    mp.mp.dps = 130
    rows = []
    for time in ('5.5', '6.4961854', '6.75', '7.5'):
        t = mp.mpf(time)
        contour = mp.invertlaplace(transform, t, method='dehoog', degree=80)
        for order in (32, 40, 48):
            approximation = mp.invertlaplace(transform, t, method='stehfest', degree=order)
            rows.append({'time': time, 'order': order,
                         'contour_to_analytic': mp.nstr(contour - mp.sin(t), 35),
                         'finite_order_signed_error': mp.nstr(approximation - mp.sin(t), 35)})
    print(json.dumps({'mpmath': mp.__version__, 'dps': 130, 'dehoog_degree': 80, 'rows': rows}, indent=1))
