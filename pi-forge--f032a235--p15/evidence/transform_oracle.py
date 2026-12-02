"""Optional SymPy comparison for all sets of independent repeating columns."""
from itertools import combinations
import json
from random import Random

import sympy as sp

from piforge import complete, derive, transform, verify_transform


def main():
    rng = Random(43015)
    rows = []
    for trial in range(24):
        d, n = trial % 4, 2 + trial % 5
        dims = [f"d{i}" for i in range(d)]
        names = [f"x{i}" for i in range(n)]
        grid = sp.Matrix(d, n, lambda i,j: sp.Rational(rng.randrange(-3,4), rng.randrange(1,5)))
        rank = grid.rank()
        table = dict(dimensions=dims, variables=[
            dict(name=name, powers={dim:str(grid[i,j]) for i,dim in enumerate(dims)})
            for j,name in enumerate(names)])
        source = derive(table)
        given = source["pivots"][:rank//2]
        expected = {frozenset(names[i] for i in group) for group in combinations(range(n),rank)
                    if set(given) <= {names[i] for i in group} and grid[:,list(group)].rank()==rank}
        choices = complete(table, given, limit=1000)
        assert not choices["truncated"]
        assert expected == {frozenset(row["repeating"]) for row in choices["completions"]}
        k = n-rank
        def as_matrix(cert):
            return sp.Matrix(n, k, lambda i,j: sp.Rational(cert["B"][i][j]))
        a = as_matrix(source)
        for row in choices["completions"]:
            target = row["certificate"]
            b = as_matrix(target)
            change = transform(table,source,target)
            verify_transform(table,source,target,change)
            # Use the Gram-matrix left inverse over Q, independent of the chosen minors.
            expected_t = (a.T*a).inv()*a.T*b
            actual = sp.Matrix(k,k,lambda i,j:sp.Rational(change["target_to_source"][i][j]))
            assert actual == expected_t
        rows.append(dict(trial=trial, D=[[str(grid[i,j]) for j in range(n)] for i in range(d)],
                         variables=n, rank=rank, given=given, checked=len(expected)))
    print(json.dumps(dict(seed=43015,sympy=sp.__version__,cases=rows),indent=2))


if __name__ == "__main__":
    main()
