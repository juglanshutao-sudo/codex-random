"""Cross size, full binary and distinct integer permutation differential check."""
from itertools import permutations, product
import json
from exam import wrong
from ward import inspect

def main():
    report = []
    for n in range(3,8):
        good = [[(j,j+1) for j in range(i%2,n-1,2)] for i in range(n)]
        for label,layers in [('original',good),('damaged',good[:-1])]:
            fail = [row for row in product((0,1),repeat=n) if wrong(row,layers)]
            perm_fail = sum(wrong(row,layers) for row in permutations(range(n)))
            actual = inspect(n,layers)
            assert actual["failed"] == len(fail)
            assert actual["first_witness"] == (''.join(map(str,fail[0])) if fail else None)
            assert bool(fail) == bool(perm_fail)
            assert bool(fail) == (label=='damaged')
            report.append(dict(wires=n,network=label,wrong_binary=len(fail),wrong_permutations=perm_fail))
    print(json.dumps(report,indent=2))
if __name__=='__main__':
    main()
