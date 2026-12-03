"""Verify a submitted transcript against external observations without calling the solver."""
from math import gcd, lcm

from records import fields, seal, validate


def require(condition, message):
    if not condition:
        raise ValueError(f"certificate rejected: {message}")


def same(actual, expected, name):
    require(seal(actual) == seal(expected), name)


def verify(request, book):
    validate(request)
    fields(book, ("format", "request", "crt", "strict_threshold", "euclid", "probe",
                  "holdout_checks", "fraction", "status", "reason"), "certificate")
    same(book["format"], "residue-fraction/1", "unknown format")
    same(book["request"], request, "external request differs")
    a, b = request["max_num"], request["max_den"]
    same(book["strict_threshold"], 2 * a * b, "strict threshold")
    steps = book["crt"]
    require(isinstance(steps, list), "CRT list")
    x, modulus = 0, 1
    conflict = False
    for i, item in enumerate(request["images"]):
        require(i < len(steps), f"missing CRT row {i}")
        row = steps[i]
        m, r = item["modulus"], item["residue"] % item["modulus"]
        g = gcd(m, modulus)
        common = {"gcd": g, "normalized": r}
        if (r - x) % g:
            same(row, dict(common, difference_mod_gcd=(r-x) % g), f"CRT conflict row {i}")
            require(len(steps) == i + 1, "rows after CRT conflict")
            conflict = True
            break
        fields(row, ("gcd", "normalized", "modulus", "x", "lift"), f"CRT row {i}")
        y = row["x"]
        period = lcm(m, modulus)
        require(type(y) is int and 0 <= y < period, f"noncanonical CRT row {i}")
        require(y % modulus == x and y % m == r, f"CRT congruences at row {i}")
        same(row, dict(common, x=y, modulus=period, lift=(y-x)//modulus), f"CRT row {i}")
        x, modulus = y, period
    if not conflict:
        require(len(steps) == len(request["images"]), "extra CRT rows")

    expected_probe, checks, fraction = None, [], None
    if conflict or modulus <= 2 * a * b:
        same(book["euclid"], [], "premature Euclidean path")
        status, reason = (("inconsistent", "crt_conflict") if conflict
                          else ("insufficient", "modulus_threshold"))
    else:
        # Check each reported integer identity, including the first stopping point.
        old_r, r = modulus, x
        old_t, t = 0, 1
        require(isinstance(book["euclid"], list), "Euclidean path")
        for i, row in enumerate(book["euclid"]):
            require(isinstance(row, list) and len(row) == 3
                    and all(type(v) is int for v in row), f"Euclidean row {i}")
            q, rem, coeff = row
            require(r > a and 0 <= rem < r and old_r == q*r + rem
                    and old_t == q*t + coeff, f"Euclidean identity {i}")
            old_r, r, old_t, t = r, rem, t, coeff
        require(r <= a and t != 0, "incomplete Euclidean path")
        n, d = (r, t) if t > 0 else (-r, -t)
        reduced, unit = gcd(abs(n), d), gcd(modulus, d)
        rem = (n - d*x) % modulus
        expected_probe = dict(numerator=n, denominator=d, denominator_in_bounds=(1 <= d <= b),
                              reduced_gcd=reduced, denominator_modulus_gcd=unit, congruence_remainder=rem)
        if not (abs(n) <= a and 1 <= d <= b and reduced == unit == 1 and rem == 0):
            status, reason = "inconsistent", "no_bounded_fraction"
        else:
            observed_checks = book["holdout_checks"]
            require(isinstance(observed_checks, list) and len(observed_checks) == len(request["holdouts"]),
                    "holdout count")
            for i, item in enumerate(request["holdouts"]):
                m = item["modulus"]
                want, unit = item["residue"] % m, gcd(d, m)
                row = observed_checks[i]
                require(isinstance(row, dict) and "predicted" in row, f"holdout row {i}")
                pred = row["predicted"]
                if unit == 1:
                    require(type(pred) is int and 0 <= pred < m and (d*pred - n) % m == 0,
                            f"holdout prediction {i}")
                    outcome = "match" if (d*want - n) % m == 0 else "mismatch"
                else:
                    require(pred is None, f"noninvertible holdout {i}")
                    outcome = "noninvertible"
                checks.append(dict(modulus=m, observed=want, denominator_gcd=unit,
                                   predicted=pred, result=outcome))
            if all(row["result"] == "match" for row in checks):
                status, reason, fraction = "certified", "unique_in_bounds", [n, d]
            else:
                status, reason = "inconsistent", "holdout_failure"
    for key, value in (("probe", expected_probe), ("holdout_checks", checks), ("status", status),
                       ("reason", reason), ("fraction", fraction)):
        same(book[key], value, key)
    return status
