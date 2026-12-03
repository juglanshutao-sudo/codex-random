"""Pure stabilizer states using Pauli operators i^p X^x Z^z.

Bit q denotes qubit q. Tuples (x,z,p) use global X-before-Z ordering.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Pauli:
    x: int
    z: int
    p: int = 0

    def __mul__(self, other):
        swaps = (self.z & other.x).bit_count()
        return Pauli(self.x ^ other.x, self.z ^ other.z,
                     (self.p + other.p + 2 * swaps) % 4)

    def conjugate(self, gate, q, target=None):
        bit = 1 << q
        x, z, p = self.x, self.z, self.p
        if gate == 'H':
            if x & z & bit:
                p += 2
            changed = (x ^ z) & bit
            x ^= changed
            z ^= changed
        elif gate == 'S':
            if x & bit:
                z ^= bit
                p += 1
        elif gate == 'CNOT':
            dest = 1 << target
            if x & bit:
                x ^= dest
            if z & dest:
                z ^= bit
        else:
            raise ValueError(f'unknown gate {gate}')
        return Pauli(x, z, p % 4)

    def label(self, n):
        phase = (self.p - (self.x & self.z).bit_count()) % 4
        sign = ('+', '+i', '-', '-i')[phase]
        return sign + ''.join('IXZY'[((self.x >> q) & 1) + 2*((self.z >> q) & 1)]
                              for q in range(n))


class State:
    def __init__(self, n):
        self.n = n
        self.rows = [Pauli(0, 1 << q) for q in range(n)]

    def gate(self, op, *qubits):
        self.rows = [row.conjugate(op, *qubits) for row in self.rows]

    def _deterministic(self, q):
        # Row elimination keeps phase. A pure stabilizer state contains +/-Zq
        # whenever Zq commutes with every generator.
        pivots = {}
        for index, row in enumerate(self.rows):
            factors = 1 << index
            while vec := row.x | (row.z << self.n):
                k = vec.bit_length() - 1
                if k not in pivots:
                    pivots[k] = (row, factors)
                    break
                other, members = pivots[k]
                row = row * other
                factors ^= members
        row = Pauli(0, 1 << q)
        factors = 0
        while vec := row.x | (row.z << self.n):
            other, members = pivots[vec.bit_length() - 1]
            row = row * other
            factors ^= members
        return row.p // 2, factors

    def measurement(self, q):
        bit = 1 << q
        observable = Pauli(0, bit).label(self.n)
        for i, row in enumerate(self.rows):
            if row.x & bit:
                return (0, 1), {
                    'kind': 'anticommutation', 'observable': observable,
                    'row': i + 1, 'generator': row.label(self.n)
                }
        outcome, factors = self._deterministic(q)
        return (outcome,), {
            'kind': 'signed_product', 'observable': observable,
            'rows': [i + 1 for i in range(self.n) if factors & (1 << i)],
            'product': Pauli(0, bit, 2 * outcome).label(self.n)
        }

    def measure_options(self, q):
        return self.measurement(q)[0]

    def select(self, q, outcome):
        bit = 1 << q
        pivot = next((i for i, row in enumerate(self.rows) if row.x & bit), None)
        if pivot is None:
            if outcome != self._deterministic(q)[0]:
                raise ValueError('zero-probability outcome')
            return
        if outcome not in (0, 1):
            raise ValueError('measurement outcome must be 0 or 1')
        anti = self.rows[pivot]
        self.rows = [row * anti if row.x & bit else row for row in self.rows]
        self.rows[pivot] = Pauli(0, bit, 2 * outcome)
