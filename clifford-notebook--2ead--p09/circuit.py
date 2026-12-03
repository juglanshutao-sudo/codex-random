"""Shared line-oriented circuit grammar. Qubit labels count from zero."""
from pathlib import Path
import sys

MAX_BYTES = 262144
MAX_QUBITS = 64
MAX_OPERATIONS = 4096


def parse(source):
    n = None
    ops = []
    for line, raw in enumerate(source.splitlines(), 1):
        words = raw.partition('#')[0].upper().split()
        if not words:
            continue
        op, *args = words
        if n is None:
            if op != 'QUBITS' or len(args) != 1 or not args[0].isascii() or not args[0].isdecimal():
                raise ValueError(f'line {line}: expected QUBITS <count>')
            n = int(args[0])
            if not 1 <= n <= MAX_QUBITS:
                raise ValueError(f'line {line}: qubit count must be 1..{MAX_QUBITS}')
            continue
        arity = {'H': 1, 'S': 1, 'CNOT': 2, 'M': 1}
        if op not in arity or len(args) != arity[op]:
            raise ValueError(f'line {line}: expected H q, S q, CNOT control target, or M q')
        if not all(a.isascii() and a.isdecimal() and len(a) <= 5 for a in args):
            raise ValueError(f'line {line}: qubit index must be a nonnegative integer')
        qs = tuple(map(int, args))
        if any(q >= n for q in qs):
            raise ValueError(f'line {line}: qubit index must be 0..{n-1}')
        if op == 'CNOT' and qs[0] == qs[1]:
            raise ValueError(f'line {line}: control and target must differ')
        ops.append((line, op, qs))
        if len(ops) > MAX_OPERATIONS:
            raise ValueError(f'line {line}: limit is {MAX_OPERATIONS} operations')
    if n is None:
        raise ValueError('missing QUBITS header')
    return n, ops


def read_circuit(name):
    if name == '-':
        data = sys.stdin.buffer.read(MAX_BYTES + 1)
    else:
        with Path(name).open('rb') as stream:
            data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError(f'input exceeds {MAX_BYTES} bytes')
    return data.decode('utf-8')
