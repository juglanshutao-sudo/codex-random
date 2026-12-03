"""Use labelled matrix multiplicities as an oracle for uniqueness."""
from collections import Counter
from itertools import product

from construct import solve
from variations import variation
from verify import verify
from verify_all import fixture, rejected


if __name__ == "__main__":
    unique = multiple = 0
    for m, n in [(m,n) for m,n in product(range(4), repeat=2)] + [(3,4)]:
        counts = Counter()
        for matrix in product(range(2), repeat=m*n):
            rows = tuple(sum(matrix[i*n:(i+1)*n]) for i in range(m))
            cols = tuple(sum(matrix[j::n]) for j in range(n))
            counts[rows,cols] += 1
        for (rows,cols), count in counts.items():
            case = fixture(rows,cols)
            first = solve(case)
            alternate = variation(case,first)
            verify(case,alternate)
            assert (alternate["kind"] == "unique-graph") == (count == 1)
            if count == 1:
                unique += 1
            else:
                a, b = ({tuple(pair) for pair in c["edges"]} for c in (first,alternate))
                assert len(a-b) == len(b-a) == 2
                multiple += 1
    case = fixture((1,2),(1,2))
    proof = variation(case,solve(case))
    for bad in [list(reversed(proof["chain"])), ["0","0"], [], [[]]]:
        rejected(verify,case,proof | {"chain":bad})
    case = fixture((1,1),(1,1))
    rejected(verify,case,solve(case) | dict(kind="unique-graph",chain=["0","1"]))
    print(f"All {unique} uniquely realizable and {multiple} multiply realizable labelled requests matched enumeration.")
    print("Each alternative differs by exactly one 2-switch. Five forged uniqueness chains rejected.")
