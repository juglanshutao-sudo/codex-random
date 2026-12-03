"""Independent V0 examples, printed as JSON for comparison with stored evidence."""
import itertools
import json
from collections import Counter
from permanent import determinant, matchings
from test_permanent import leibniz

cases = []
for bits in itertools.product([-1, 1], repeat=4):
    a, b, c, d = bits
    m = [[a, b], [c, d]]
    det = determinant(m)
    cases.append(dict(signs=bits, det=det, permutation_det=leibniz(m), score=det ** 2))
matrix = [[0, 1, 0], [1, 0, 0], [1, 1, 1]]
print(json.dumps(dict(k22=cases, distribution=Counter(x['score'] for x in cases),
                      pivot_matrix=matrix, pivot_det=determinant(matrix),
                      pivot_permanent=matchings(matrix)), indent=2))
