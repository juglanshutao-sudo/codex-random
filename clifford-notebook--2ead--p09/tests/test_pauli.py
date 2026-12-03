import itertools
import unittest
from stabilizer import Pauli, State


def apply_pauli(row, basis):
    index, value = basis
    sign = (-1) ** ((index & row.z).bit_count() % 2)
    return index ^ row.x, value * sign * (1j ** row.p)


class SignChecks(unittest.TestCase):
    def test_full_pauli_products_on_basis(self):
        rows = [Pauli(*args) for args in itertools.product(range(4), repeat=3)]
        for a, b in itertools.product(rows, repeat=2):
            product = a * b
            for k in range(4):
                self.assertEqual(apply_pauli(product, (k, 1)),
                                 apply_pauli(a, apply_pauli(b, (k, 1))))

    def test_single_qubit_conjugation(self):
        for row, h, s in [(Pauli(1, 0), '+Z', '+Y'), (Pauli(1, 1, 1), '-Y', '-X'),
                          (Pauli(0, 1), '+X', '+Z')]:
            self.assertEqual(row.conjugate('H', 0).label(1), h)
            self.assertEqual(row.conjugate('S', 0).label(1), s)

    def test_bell(self):
        state = State(2)
        state.gate('H', 0)
        state.gate('CNOT', 0, 1)
        self.assertEqual(state.measure_options(1), (0, 1))
        state.select(1, 1)
        self.assertEqual(state.measure_options(0), (1,))
        self.assertEqual(state.measure_options(1), (1,))
        with self.assertRaises(ValueError):
            state.select(0, 0)


if __name__ == '__main__':
    unittest.main()
