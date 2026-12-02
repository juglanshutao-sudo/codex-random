"""Repeatable scale probe for sparse chains, excluding parsing and JSON formatting."""
from time import perf_counter
import json
import platform

from network import validate, closure
from model import search, verify_witness


def measure(n):
    names = [f'i{i}' for i in range(n)]
    rows = [{'id': f'm{i}', 'left': names[i], 'right': names[i+1], 'allow':['meets']}
            for i in range(n-1)]
    names, constraints = validate({'intervals':names, 'constraints':rows})
    start = perf_counter()
    matrix, trace, local_ok = closure(names, constraints)
    elapsed_local = perf_counter() - start
    start = perf_counter()
    result = search(names, constraints, matrix, 10000)
    elapsed_exact = perf_counter() - start
    assert local_ok and result['global'] == 'satisfiable'
    assert not verify_witness(names, constraints, result['witness'])
    assert matrix[0][-1] == {'before'} and result['witness'][names[-1]][1] == n
    return {'intervals': n, 'given': len(rows), 'trace_steps': len(trace),
            'visited': result['visited'], 'closure_seconds': round(elapsed_local,6),
            'exact_seconds': round(elapsed_exact,6)}

if __name__ == '__main__':
    print(json.dumps({'python': platform.python_version(), 'platform':platform.platform(),
                      'cases':[measure(n) for n in (8,16,32,64)]},indent=2))
