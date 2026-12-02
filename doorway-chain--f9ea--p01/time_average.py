"""Propagate finite-horizon occupancy moments and the probability of no crossing."""
import itertools
import math
import sys
from doorway import GRAPHS, METHODS, TIMES, Rows, transition


def moments(matrix, initial, m, times):
    """Initial mass is entirely left of m. Count post-transition right visits."""
    columns = list(zip(*matrix))
    if any(initial[m:]) or not math.isclose(sum(initial), 1):
        raise ValueError("expected a normalized initial distribution on the left")
    law = initial[:]
    # first[j] = E[S_t 1{X_t=j}], with S_t the cumulative right visits.
    first = [0.0] * len(law)
    # Left-side killed chain: mass is lost as soon as a trajectory crosses.
    surviving = initial[:m]
    left_columns = [column[:m] for column in columns[:m]]
    second_moment = 0.0
    results = {}
    for t in range(1, max(times)+1):
        law = [sum(a*b for a,b in zip(law,col)) for col in columns]
        transported = [sum(a*b for a,b in zip(first,col)) for col in columns]
        right = sum(law[m:])
        second_moment += 2*sum(transported[m:]) + right
        first = [v + (law[j] if j>=m else 0) for j,v in enumerate(transported)]
        surviving = [sum(a*b for a,b in zip(surviving,col)) for col in left_columns]
        if t in times:
            mean = sum(first)/t
            variance = second_moment/t**2 - mean**2
            if variance < -1e-12:
                raise ArithmeticError("negative finite-horizon variance")
            results[t] = (mean, max(0,variance), sum(surviving))
    return results


def distribution_rows():
    for graph,m,r,method in itertools.product(GRAPHS,(6,12,24),(1,4),METHODS):
        matrix, target = transition(graph,m,r,method)
        initial = [w/sum(target[:m]) for w in target[:m]] + [0.0]*m
        for t,(mean,var,uncrossed) in moments(matrix,initial,m,TIMES).items():
            bias = mean - r/(1+r)
            yield dict(graph=graph,m=m,r=r,method=method,t=t,expected_occupancy=mean,
                       expected_bias=bias,population_sd=math.sqrt(var),
                       population_rms_error=math.sqrt(var+bias*bias),
                       probability_zero_crossings=uncrossed)


if __name__ == '__main__':
    emit = Rows(sys.stdout)
    for row in distribution_rows():
        emit(row)
