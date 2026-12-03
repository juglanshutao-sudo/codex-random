"""Development cross-check using optional SciPy, separate 4-component formulation."""
import csv
from pathlib import Path
import random
import sys

from scipy.optimize import linprog

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fieldcard import classify


def oracle(row, quartz, ratio):
    # Unknowns Q, A, P, M and a common positive interior slack.
    # Sum exactly 100 because F is known absent in this data set.
    constraints = [[0,0,0,1,1]]
    rhs = [90]
    for i, k in enumerate("QAPM"):
        v = row[k]
        if v == "tr":
            low, high, strict = 0, float(row["trace_limit"]), 1
        else:
            delta = float(row["resolution"])/2
            low, high, strict = max(0,float(v)-delta), min(100,float(v)+delta), 0
        for sign, endpoint in [(-1,low),(1,high)]:
            coeff = [0,0,0,0,strict]
            coeff[i] = sign
            constraints.append(coeff)
            rhs.append(sign*endpoint)
    for sign, cut in [(-1,quartz[0]),(1,quartz[1])]:
        constraints.append([sign*(100-cut),-sign*cut,-sign*cut,0,0])
        rhs.append(0)
    for sign, cut in [(-1,ratio[0]),(1,ratio[1])]:
        constraints.append([0,sign*(100-cut),-sign*cut,0,0])
        rhs.append(0)
    solution = linprog([0,0,0,0,-1], A_ub=constraints,b_ub=rhs,A_eq=[[1,1,1,1,0]],
                       b_eq=[100], bounds=[(0,100)]*5, method="highs")
    return solution.success and solution.x[-1] > 1e-8


def main():
    with (ROOT/'examples/rounding.csv').open() as f:
        samples = list(csv.DictReader(f))
    rng = random.Random(85605)
    for n in range(64):
        cuts = sorted(rng.sample(range(1,100),3))
        counts = [b-a for a,b in zip([0,*cuts],[*cuts,100])]
        samples.append(dict(sample_id=str(n),resolution='1',F='0', **dict(zip('QAPM',map(str,counts)))))
    strata = [((0,5),'10 9 8 7 6'), ((5,20),'10* 9* 8* 7* 6*'),
              ((20,60),'5 4 3b 3a 2'), ((60,90),'1b'), ((90,100),'1a')]
    checked = 0
    for row in samples:
        expected = set()
        for q, names in strata:
            fields = names.split()
            divisions = [0,10,35,65,90,100] if len(fields) == 5 else [0,100]
            for field,left,right in zip(fields,divisions,divisions[1:]):
                checked += 1
                if oracle(row,q,(left,right)):
                    expected.add(field)
        actual = classify(row,'modal')['rounding']['possible_fields']
        if set(actual) != expected:
            raise AssertionError((row,actual,expected))
    print(f'{len(samples)} compositions × 17 fields = {checked} independent LP comparisons matched')


if __name__ == '__main__':
    main()
