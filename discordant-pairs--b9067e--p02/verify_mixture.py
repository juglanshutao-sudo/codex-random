"""Cross-check operating characteristics by direct four-cell multinomial enumeration."""
from fractions import Fraction as F
from math import comb, lcm
from verify_boundaries import exact_text_as_fraction, oracle, query


def direct(n, rho, q, diagonal_share, alpha):
    # Fractions for 00, 01, 10, 11; vary even the division of concordant mass.
    cells = [(1-rho)*diagonal_share, rho*q, rho*(1-q), (1-rho)*(1-diagonal_share)]
    den = lcm(*(p.denominator for p in cells))
    numer = [int(p*den) for p in cells]
    powers = [[v**x for x in range(n+1)] for v in numer]
    reject = []
    for d in range(n+1):
        intervals, _ = oracle(d,F(1,2),alpha)
        reject.append({k: [not bounds or not bounds[0] <= b <= bounds[1] for b in range(d+1)]
                       for k,bounds in intervals.items()})
    totals = {"exact":0, "mid":0}
    normalization = 0
    for a in range(n+1):
        for b in range(n-a+1):
            for c in range(n-a-b+1):
                e = n-a-b-c
                multiplicity = comb(n,a)*comb(n-a,b)*comb(n-a-b,c)
                weight = multiplicity*powers[0][a]*powers[1][b]*powers[2][c]*powers[3][e]
                normalization += weight
                for key in totals:
                    if reject[b+c][key][b]:
                        totals[key] += weight
    assert normalization == den**n
    return {k:F(v,normalization) for k,v in totals.items()}


if __name__ == "__main__":
    checked = 0
    for n, alpha in [(1,".5"), (7,".05"), (16,".05")]:
        rows = query("mixture",str(n),"--rho","0","1/2","19/20","1",
                     "--q","0","1/5","1/2","4/5","1","--alpha",alpha)
        assert len(rows) == 20
        for row in rows:
            rho,q = F(row["rho"]), F(row["q"])
            _, fixed = oracle(n,q,F(alpha))
            assert row["estimand"] == ("size" if q==F(1,2) else "power")
            for share in [F(0),F(1,3),F(1,2),F(1)]:
                independent = direct(n, rho, q, share, F(alpha))
                for key in ("exact","mid"):
                    assert exact_text_as_fraction(row[key]["mixture_fraction"]) == independent[key]
                    assert row[key]["mixture_rate"] == float(independent[key])
                    assert exact_text_as_fraction(row[key]["fixed_d_equals_n_fraction"]) == fixed[key]
                checked += 1
            if n == 16 and q == F(1,2):
                print("N=16 alpha=.05 rho",rho,"exact",row["exact"]["mixture_rate"],
                      "mid",row["mid"]["mixture_rate"])
    print("direct four-cell multinomial: verified",checked,"model configurations;",
          "normalization and fixed-D controls agree")
