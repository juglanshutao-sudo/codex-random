"""Integer-only bounded rational reconstruction with a replayable Euclidean path."""
from math import gcd


def euclidean_probe(x, modulus, max_num, max_den):
    """Require modulus > 2*max_num*max_den and 0 <= x < modulus."""
    if not (max_num >= 0 and max_den >= 1 and 0 <= x < modulus
            and modulus > 2 * max_num * max_den):
        raise ValueError("invalid bounded reconstruction parameters")
    old_r, r = modulus, x
    old_t, t = 0, 1
    trace = []
    while r > max_num:
        quotient, remainder = divmod(old_r, r)
        coefficient = old_t - quotient * t
        trace.append([quotient, remainder, coefficient])
        old_r, r = r, remainder
        old_t, t = t, coefficient
    n, d = (r, t) if t > 0 else (-r, -t)
    facts = {
        "numerator": n, "denominator": d, "denominator_in_bounds": 1 <= d <= max_den,
        "reduced_gcd": gcd(n, d), "denominator_modulus_gcd": gcd(d, modulus),
        "congruence_remainder": (n - d * x) % modulus,
    }
    return trace, facts


def admissible(facts):
    return (facts["denominator_in_bounds"] and facts["reduced_gcd"] == 1
            and facts["denominator_modulus_gcd"] == 1 and facts["congruence_remainder"] == 0)
