"""Compare a structural prediction to exact unpivoted LDLᵀ arithmetic."""
from fractions import Fraction
from graphs import Graph
from symbolic import eliminate

def compare_matrix(matrix, method):
    if not isinstance(matrix, list) or not 1 <= len(matrix) <= 32:
        raise ValueError("expected a square integer matrix of size 1..32")
    n = len(matrix)
    for row in matrix:
        if not isinstance(row,list) or len(row) != n or any(type(v) is not int for v in row):
            raise ValueError("every row must contain n integers")
    if any(matrix[i][j] != matrix[j][i] for i in range(n) for j in range(i)):
        raise ValueError("matrix must be symmetric")
    graph = Graph(n, [(j,i) for i in range(n) for j in range(i) if matrix[i][j]])
    symbolic = eliminate(graph,method)
    order = symbolic.order
    work = [[Fraction(matrix[i][j]) for j in order] for i in order]
    numeric_entries = set()
    diagonal = []
    for k in range(n):
        pivot = work[k][k]
        if pivot <= 0:
            raise ValueError(f"matrix must be positive definite: pivot at vertex {order[k]} is {pivot}")
        diagonal.append(str(pivot))
        for i in range(k+1,n):
            if not work[i][k]:
                continue
            numeric_entries.add((order[k],order[i]))
            factor = work[i][k] / pivot
            for j in range(k+1,i+1):
                work[i][j] -= factor * work[j][k]
    predicted = {(step.pivot,v) for step in symbolic.steps for v in step.neighbors}
    if numeric_entries - predicted:
        raise ArithmeticError("numeric factor contains an entry outside the structural envelope")
    return dict(order=order, symbolic_nnz=symbolic.nnz, exact_nnz=n+len(numeric_entries),
                diagonal=diagonal, vanished=sorted(predicted-numeric_entries))
