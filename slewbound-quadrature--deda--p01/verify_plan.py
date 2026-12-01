"""Check one-step worst posterior widths with an independent area formula + SciPy optimizer."""
import csv
import sys
from itertools import product
from scipy.optimize import minimize_scalar
from slewbound import midpoint_prospect, solve


def width(h, a, b, cap):
    # L=1, floor=0. Triangle above a chord, minus the two clipped tips.
    positive_tip = max(0, (a+b+h)/2-cap)
    negative_tip = max(0, (h-a-b)/2)
    return (h*h-(a-b)**2)/2 - positive_tip**2 - negative_tip**2


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["a","b","h","ceiling","worst_rate","worst_width","guaranteed_gain","oracle_width","absolute_difference"])
    for cap in (1, 4):
        for a,b,h in product(range(cap+1), range(cap+1), range(1,9)):
            if abs(a-b) > h:
                continue
            gap = solve([(0,a),(h,b)], 0, cap, 1)["gaps"][0]
            plan = midpoint_prospect(gap, 0, cap, 1)
            d = h/2
            lo,hi = max(0, a-d, b-d), min(cap, a+d, b+d)
            def posterior(y):
                return width(d, a, y, cap) + width(d, y, b, cap)
            oracle = max(posterior(lo), posterior(hi))
            if lo < hi:
                fit = minimize_scalar(lambda y: -posterior(y), bounds=(lo,hi),
                                      method="bounded", options={"xatol": 1e-12})
                assert fit.success
                oracle = max(oracle, -fit.fun)
            delta = abs(float(plan["worst_width"])-oracle)
            assert delta < 1e-10
            assert abs(width(h,a,b,cap)-float(plan["guaranteed_gain"])-oracle) < 1e-10
            assert abs(posterior(float(plan["worst_rate"]))-oracle) < 1e-10
            writer.writerow([a,b,h,cap,plan["worst_rate"],plan["worst_width"],
                             plan["guaranteed_gain"],format(oracle,".14g"),format(delta,".6g")])


if __name__ == "__main__":
    main()
