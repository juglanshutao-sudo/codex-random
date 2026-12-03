"""Explain the sign of the synthetic budget covariance before and after removing rent."""
import csv
import json
from fractions import Fraction
from pathlib import Path
from statistics import mean


def population_cov(rows, center):
    mx,my = center
    return mean((x-mx)*(y-my) for x,y in rows)


def explain(budgets, retained):
    groups = {}
    for row in budgets:
        total = sum(row[k] for k in retained)
        point = (Fraction(row['food'],total),Fraction(row['transport'],total))
        groups.setdefault(row['rent'],[]).append(point)
    all_points = sum(groups.values(),[])
    center = tuple(map(mean,zip(*all_points)))
    within = between = Fraction(0)
    details = []
    for rent, points in groups.items():
        mx,my = map(mean,zip(*points))
        weight = Fraction(len(points),len(all_points))
        cov = population_cov(points,(mx,my))
        w = weight * cov
        b = weight*(mx-center[0])*(my-center[1])
        within += w
        between += b
        details.append(dict(rent=rent,n=len(points),mean_food=float(mx),mean_transport=float(my),
                            group_covariance=float(cov),within_contribution=float(w),between_contribution=float(b)))
    total = population_cov(all_points,center)
    assert within+between==total
    return dict(keep=retained,groups=details,within=float(within),between=float(between),
                total=float(total),exact_identity=[str(within),str(between),str(total)])


if __name__=='__main__':
    path = Path(__file__).resolve().parent/'data/budget.csv'
    with path.open() as f:
        rows = [{k:int(v) for k,v in row.items() if k!='sample'} for row in csv.DictReader(f)]
    print(json.dumps([explain(rows,parts) for parts in
                      (['food','transport','utilities','rent'],['food','transport','utilities'])],indent=2))
