"""Compare per-leg rounding with rounding the proportional sum, in millimetres."""
from fractions import Fraction


def nearest(x):
    return (1 if x >= 0 else -1) * ((2 * abs(x.numerator) + x.denominator) // (2*x.denominator))


def trial(weights, error):
    total = sum(weights)
    direct = [nearest(Fraction(-error*w, total)) for w in weights]
    chain = [0]
    for i in range(1, len(weights)+1):
        chain.append(nearest(Fraction(-error*sum(weights[:i]), total)))
    return direct, [b-a for a,b in zip(chain, chain[1:])]


for weights, error in [([40,40,40], 1), ([40,40,40], -1), ([80,70,95,55],5)]:
    naive, chain = trial(weights,error)
    print(f"distance_m={weights} error_mm={error:+d}")
    for name,corrections in [('individual',naive), ('cumulative',chain)]:
        print(f"  {name}: {corrections} final_error_mm={error+sum(corrections):+d}")
