"""Sharp bounds for the realized sales shortfall under D >= Y on every tie."""
from numbers import Integral


def loss_bounds(ties, periods, max_sale, ceiling):
    if ceiling is not None:
        if isinstance(ceiling, bool) or not isinstance(ceiling, Integral) or not max_sale <= ceiling <= 1_000_000:
            raise ValueError("demand ceiling must be an integer >= largest sale and <= 1000000")
        upper = sum(n * (int(ceiling) - cap) for cap, n in ties.items()) / periods
    else:
        upper = None if ties else 0.0
    return dict(lower=0.0, upper=upper, demand_ceiling=ceiling)
