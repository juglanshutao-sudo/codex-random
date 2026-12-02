"""Explore the theorem independently of any proof-file representation."""
import json
from math import gcd, isqrt


def prime(n):
    return n >= 2 and all(n % d for d in range(2, isqrt(n) + 1))


def partial(n, limit):
    rest = n - 1
    factors = []
    for q in range(2, limit + 1):
        if not prime(q) or rest % q:
            continue
        power = 1
        while rest % q == 0:
            power *= q
            rest //= q
        bases = [a for a in range(2, min(n, 17))
                 if pow(a, n-1, n) == 1 and gcd(pow(a, (n-1)//q, n)-1, n) == 1]
        factors.append({"q": q, "power": power, "bases_through_16": bases})
        if ((n-1)//rest)**2 > n:
            break
    F = (n-1)//rest
    return {"n": n, "limit": limit, "F": F, "R": rest, "factors": factors,
            "sufficient": F*F > n and all(x["bases_through_16"] for x in factors)}


if __name__ == "__main__":
    rows = [partial(n, 7) for n in range(3, 601)]
    passed = [x["n"] for x in rows if x["sufficient"]]
    print(json.dumps({"range": [3, 600], "limit": 7, "bases": [2, 16],
        "proved": len(passed), "false_proofs": [n for n in passed if not prime(n)],
        "missed_primes": [n for n in range(3, 601) if prime(n) and n not in passed],
        "fermat_base_2_composite_passes": [n for n in range(3,601) if not prime(n) and pow(2,n-1,n)==1],
        "cases": [partial(n, lim) for n,lim in [(97,2),(211,2),(561,7)]]}, indent=2))
