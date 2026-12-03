"""Re-run the registered probe using SciPy; only this script needs SciPy."""
import json
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import maximum_bipartite_matching


def size(n, edges):
    rows, cols = zip(*edges) if edges else ([], [])
    matrix = csr_matrix(([1] * len(edges), (rows, cols)), shape=(n, n))
    return int((maximum_bipartite_matching(matrix, perm_type="column") >= 0).sum())


if __name__ == "__main__":
    diagonal = [(0, 0), (1, 1), (2, 2)]
    for edges in (diagonal, diagonal + [(0, 1), (1, 0)]):
        print(json.dumps({"edges": edges, "base": size(3, edges), "after": [
            [e, size(3, [q for q in edges if q != e])] for e in edges]}))
