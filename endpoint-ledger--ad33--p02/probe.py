"""V0: binary64 feasibility probe on the integral of (1-x)^(-1/2)."""
import json
import math


def probe(cutoff=5.0, half_intervals=256):
    step = cutoff / half_intervals
    naive = []
    aware = []
    rounded = []
    for k in range(-half_intervals, half_intervals + 1):
        t = step * k
        q = math.exp(-abs(math.pi * math.sinh(t)))
        d = q / (1 + q)
        x = d if k < 0 else 1 - d
        weight = math.pi * math.cosh(t) * d * (1-d)
        weight *= step * (0.5 if abs(k) == half_intervals else 1)
        aware.append(weight / math.sqrt(1-d if k < 0 else d))
        if x == 1:
            rounded.append([k, d])
        else:
            naive.append(weight / math.sqrt(1-x))
    reference = 2.0
    estimates = [math.fsum(naive), math.fsum(aware)]
    errors = [abs(v-reference) for v in estimates]
    return dict(cutoff=cutoff, half_intervals=half_intervals,
                naive=estimates[0], aware=estimates[1], reference=reference,
                naive_error=errors[0], aware_error=errors[1],
                gain_using_ulp_floor=errors[0]/max(errors[1],math.ulp(reference)),
                rounded_nodes=rounded)


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2, allow_nan=False))
