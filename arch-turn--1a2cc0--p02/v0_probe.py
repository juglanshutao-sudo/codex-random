"""Can a residual-converged Newton iterate lie beyond both turning points?"""
import json
from math import hypot


def force(x):
    height = 0.15
    current = height * (1 - x)
    return 2 * current * (1 / hypot(1, current) - 1 / hypot(1, height)) / height**3


if __name__ == "__main__":
    # Independent displacement scan locates the first peak without differentiating.
    scan = [(force(i / 10000), i / 10000) for i in range(10001)]
    peak, x_peak = max(scan)
    target = 1.05 * peak
    x = 2.
    trace = []
    for step in range(40):
        error = force(x) - target
        trace.append(dict(iteration=step, x=x, residual=abs(error)))
        if abs(error) <= 1e-11:
            break
        tangent = (force(x + 1e-5) - force(x - 1e-5)) / 2e-5
        x -= error / tangent
    passed = trace[-1]["residual"] <= 1e-11 and x > 2 and max(scan)[0] < target
    print(json.dumps(dict(rise_over_full_span=0.075, first_peak=peak, x_peak=x_peak,
                          target=target, trace=trace, success=passed), indent=2))
    assert passed
