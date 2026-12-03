"""Independent rational certificates for the two remainder integrals and CRVZ."""
import csv
import sys
from fractions import Fraction as F
from crossover import ReferenceOrder, analyse, sci, truth_value


def remainder_bounds(q, n, depth=48):
    """Bound the two positive absolute log-family remainders."""
    # Integral q^n x^n/(1+qx). Even-length alternating expansion is lower.
    direct_lo = sum((-q)**j / (n+j+1) for j in range(depth)) * q**n
    direct_hi = direct_lo + q**(n+depth)/(n+depth+1)
    # u=1-qx: integrate u^n/(2-u) over [1-q,1], then scale by 1/(q*2^n).
    def moment(j):
        k = n+j+1
        return (1-(1-q)**k) / (q*2**k*k)
    euler_lo = sum(moment(j) for j in range(depth))
    euler_hi = euler_lo + 2 * moment(depth)
    return (direct_lo, direct_hi), (euler_lo, euler_hi)


def decimal_bounds(lo, hi, places=10):
    """Directed rounding for display of the certificate."""
    scale = 10**places
    def fixed(index):
        return f"{index//scale}.{index%scale:0{places}d}"
    return fixed(lo*scale//1), fixed(-((-hi*scale)//1))


def finite_boundary(n):
    """For even n both sums lie below S; sorting the rational sums suffices."""
    assert n % 2 == 0
    lo, hi = F(0), F(1)
    for _ in range(28):
        q = (lo+hi)/2
        direct = sum((-q)**j/(j+1) for j in range(n))
        euler = sum((1-(1-q)**k)/(k*q*2**k) for k in range(1,n+1))
        if euler > direct:
            hi = q
        else:
            lo = q
    return decimal_bounds(lo, hi)


def crvz(terms):
    """Cohen–Rodriguez Villegas–Zagier Algorithm 1 with rational arithmetic."""
    n = len(terms)
    prev, d = 1, 3
    for _ in range(1,n):
        prev, d = d, 6*d-prev
    b, c, weighted = F(-1), F(-d), F(0)
    for k, a in enumerate(terms):
        c = b-c
        weighted += c*a
        b *= F(2*(k+n)*(k-n), (2*k+1)*(k+1))
    return weighted/d, d


def run():
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["q","N","ratio_lower","ratio_upper","trunc_winner","binary_winner",
                  "binary_ratio","CRVZ_trunc","CRVZ_relative_bound"])
    for q in [F(11,20), F(1,2)]:
        report = analyse(q, "log", 80)
        ref, _ = truth_value(q,"log",80)
        order = ReferenceOrder(q,"log")
        for n in [*range(1,11),16,32,64,80]:
            row = report["rows"][n-1]
            direct, euler = remainder_bounds(q,n)
            lo, hi = euler[0]/direct[1], euler[1]/direct[0]
            assert lo > 1 or hi < 1, (q, n, "uncertain")
            assert row["trunc_winner"] == ("direct" if lo > 1 else "euler")
            acc, d = crvz([q**j/(j+1) for j in range(n)])
            # Proposition 1: |A-S| <= S/d. Certify against rational cutoffs.
            assert order.compare(acc*d/(d+1)) >= 0 and order.compare(acc*d/(d-1)) <= 0
            out.writerow([q,n,*decimal_bounds(lo,hi),row["trunc_winner"],row["binary_winner"],
                          row["binary_ratio"],sci(acc-ref),f"1/{d}"])


if __name__ == "__main__":
    if sys.argv[1:] == ["--boundaries"]:
        out = csv.writer(sys.stdout, lineterminator="\n")
        out.writerow(["N","q_lower","q_upper"])
        for n in (4,8,16,32,64):
            out.writerow([n,*finite_boundary(n)])
    else:
        run()
