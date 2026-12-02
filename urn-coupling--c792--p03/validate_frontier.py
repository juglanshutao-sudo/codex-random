"""Optional independent LP comparison for the exact frontier (SciPy/HiGHS)."""
from fractions import Fraction as F
from random import Random

import numpy as np
import scipy
from scipy.optimize import linprog

from urn import FIXTURES, read_cases
from urn_frontier import at_least, frontier
from urn_model import Case


def lp_optimum(case, threshold):
    k = len(case.p)
    costs = np.array([float((x-y)**2) for x in case.payoff for y in case.payoff])
    rows = np.repeat(np.eye(k), k, axis=1)
    cols = np.tile(np.eye(k), (1,k))
    result = linprog(costs, A_ub=[-np.eye(k).ravel()], b_ub=[-float(threshold)],
                     A_eq=np.vstack([rows,cols]), b_eq=list(map(float,case.p+case.q)),
                     bounds=(0,None), method='highs')
    if not result.success:
        raise RuntimeError(result.message)
    mean = sum((p-q)*f for p,q,f in zip(case.p,case.q,case.payoff))
    return result.fun-float(mean**2)


def main():
    rng = Random(391027)
    cases = read_cases(FIXTURES) + read_cases(FIXTURES.parent/'frontier-bends.json')
    for k in [2,3,4,5,6,8,10,12]:
        p = [rng.randrange(7) for _ in range(k)]
        q = [rng.randrange(7) for _ in range(k)]
        p[0] += 1
        q[-1] += 1
        cases.append(Case.from_dict(dict(name=f'stress-{k}',labels=[str(i) for i in range(k)],
                           p=p,q=q,payoff=[str(F(rng.randrange(-9,10),3)) for _ in range(k)])))
    print(f'SciPy {scipy.__version__}, NumPy {np.__version__}, HiGHS method')
    tests = 0
    worst = 0.0
    for case in cases:
        points = frontier(case)
        end = sum(min(x,y) for x,y in zip(case.p,case.q))
        assert end == points[-1].agreement
        thresholds = sorted({end*F(i,8) for i in range(9)} | {p.agreement for p in points})
        error = max(abs(float(at_least(points,t).variance)-lp_optimum(case,t)) for t in thresholds)
        print(f'{case.name:16} k={len(case.p):2}  vertices={len(points):2}  LPs={len(thresholds):2}  max_error={error:.2e}')
        tests += len(thresholds)
        worst = max(worst,error)
    if worst > 1e-8:
        raise ValueError('exact solver differs from independent LP by more than 1e-8')
    print(f'{tests} independent LP objectives across {len(cases)} cases; maximum absolute error {worst:.3g}.')


if __name__ == '__main__':
    main()
