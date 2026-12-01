"""Enumerate all distinct weighted diagonal-plus-cyclic-shift matrices in a small panel."""
import itertools
import json
from collections import Counter
from math import prod
from pathlib import Path
from tempfile import TemporaryDirectory

from rank import reduce_rows
from study import raw_writer


PANEL = [(p, n) for p in (2, 3, 5) for n in range(2, 4 if p == 5 else 6)]


def assignments(n, p, model):
    values = range(1, p)
    if model == "independent":
        for weights in itertools.product(values, repeat=2*n):
            yield weights[:n], weights[n:]
        return
    if model != "row_col_factors":
        raise ValueError("unknown assignment model")
    # The cycle is connected. Fixing r[0]=1 removes the common scaling symmetry.
    for choices in itertools.product(values, repeat=2*n-1):
        row = (1,) + choices[:n-1]
        col = choices[n-1:]
        yield (tuple(row[i] * col[i] % p for i in range(n)),
               tuple(row[i] * col[(i+1) % n] % p for i in range(n)))


def run_cycles(out):
    out.mkdir(parents=True, exist_ok=True)
    summary = []
    with TemporaryDirectory(dir=out) as tmp:
        tmp = Path(tmp)
        with raw_writer(tmp / "cycle-assignments.csv.gz",
                        ["prime", "order", "model", "diagonal", "cyclic_shift", "det_mod", "field_rank"]) as csv:
            for p, n in PANEL:
                for model in ("independent", "row_col_factors"):
                    ranks = Counter()
                    for diagonal, shift in assignments(n, p, model):
                        matrix = [[0]*n for _ in range(n)]
                        for i in range(n):
                            matrix[i][i] = diagonal[i]
                            matrix[i][(i+1) % n] = shift[i]
                        rank = len(reduce_rows(matrix, n, p)[2])
                        det = (prod(diagonal) + (-1)**(n-1) * prod(shift)) % p
                        if rank != n-1+int(det != 0):
                            raise ArithmeticError("rank disagrees with determinant and minor")
                        ranks[rank] += 1
                        csv.writerow([p, n, model, " ".join(map(str, diagonal)),
                                      " ".join(map(str, shift)), det, rank])
                    total, deficient = sum(ranks.values()), ranks[n-1]
                    if model == "independent":
                        expected_total = (p-1)**(2*n)
                        expected_deficient = (p-1)**(2*n-1)
                    else:
                        expected_total = (p-1)**(2*n-1)
                        expected_deficient = expected_total if n % 2 == 0 or p == 2 else 0
                    if (total, deficient) != (expected_total, expected_deficient):
                        raise ArithmeticError("enumeration disagrees with closed-form counts")
                    summary.append(dict(prime=p, order=n, model=model, structural_rank=n,
                                        feasible_ranks=sorted(ranks.keys()),
                                        deficient=deficient, full=total-deficient, distinct=total))
        (tmp / "cycle-summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf8")
        for artifact in tmp.iterdir():
            artifact.replace(out / artifact.name)
    return summary
