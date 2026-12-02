"""Produce CRT, rational reconstruction and holdout witnesses."""
from math import gcd

from records import validate
from reconstruction import admissible, euclidean_probe


def merge_images(images):
    x, modulus = 0, 1
    steps = []
    for item in images:
        m, r = item["modulus"], item["residue"] % item["modulus"]
        g = gcd(modulus, m)
        step = {"gcd": g, "normalized": r}
        steps.append(step)
        if (r - x) % g:
            step["difference_mod_gcd"] = (r - x) % g
            return steps, x, modulus, False
        period = m // g
        k = (r - x) // g * pow(modulus // g, -1, period) % period if period > 1 else 0
        x += k * modulus
        modulus *= period
        step.update(lift=k, x=x, modulus=modulus)
    return steps, x, modulus, True


def test_holdout(n, d, item):
    m = item["modulus"]
    observed = item["residue"] % m
    g = gcd(d, m)
    predicted = n * pow(d, -1, m) % m if g == 1 else None
    return {"modulus": m, "observed": observed, "denominator_gcd": g, "predicted": predicted,
            "result": ("noninvertible" if g != 1 else "match" if predicted == observed else "mismatch")}


def solve(request):
    validate(request)
    steps, x, modulus, consistent = merge_images(request["images"])
    a, b = request["max_num"], request["max_den"]
    book = {"format": "residue-fraction/1", "request": request, "crt": steps,
            "strict_threshold": 2 * a * b, "euclid": [], "probe": None,
            "holdout_checks": [], "fraction": None}
    if not consistent:
        return dict(book, status="inconsistent", reason="crt_conflict")
    if modulus <= 2 * a * b:
        return dict(book, status="insufficient", reason="modulus_threshold")
    book["euclid"], probe = euclidean_probe(x, modulus, a, b)
    book["probe"] = probe
    if not admissible(probe):
        return dict(book, status="inconsistent", reason="no_bounded_fraction")
    n, d = probe["numerator"], probe["denominator"]
    checks = [test_holdout(n, d, item) for item in request["holdouts"]]
    book["holdout_checks"] = checks
    if any(check["result"] != "match" for check in checks):
        return dict(book, status="inconsistent", reason="holdout_failure")
    return dict(book, status="certified", reason="unique_in_bounds", fraction=[n, d])
