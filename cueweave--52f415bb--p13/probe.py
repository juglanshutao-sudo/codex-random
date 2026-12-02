"""Independent integer half-beat scan vs the production scheduler."""
from fractions import Fraction as F
from itertools import combinations
from collections import Counter
import csv
import sys
from cueweave import earliest


def probe():
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['loop_beats','cases','later_than_naive','mismatches'])
    total = Counter()
    for loop in range(2,10):
        counts = Counter()
        for size in range(1,min(3,loop)+1):
            for gates in combinations(range(loop),size):
                for pickup in range(2*loop+1):
                    for req in range(2*loop+1):
                        def scan(begin):
                            t = begin
                            while t % (2*loop) not in {2*g for g in gates}:
                                t += 1
                            return t
                        expected = scan(req + pickup)
                        actual = earliest(0,loop,gates,F(req,2),F(pickup,2))
                        counts['cases'] += 1
                        counts['deferred'] += expected != scan(req)
                        counts['errors'] += 2*actual != expected
        total.update(counts)
        out.writerow([loop,counts['cases'],counts['deferred'],counts['errors']])
    out.writerow(['total',total['cases'],total['deferred'],total['errors']])
    return bool(total['errors'])

if __name__ == '__main__':
    raise SystemExit(probe())
