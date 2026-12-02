import unittest
from copy import deepcopy
from analysis import check_complement, complement_proof
from packing import certificate, verify

class ProofTests(unittest.TestCase):
    def test_optional_exact(self):
        doc = certificate([4, 4, 6, 6], 10, 2)
        doc['exact_optimum'] = 2
        self.assertEqual(verify(doc), 3)
        for fake in (3, 777, False, 2.0):
            doc['exact_optimum'] = fake
            with self.assertRaises(ValueError):
                verify(doc)

    def test_optimum_check_size_limit(self):
        doc = certificate([1] * 17, 20, 4)
        doc['exact_optimum'] = 1
        with self.assertRaisesRegex(ValueError, "16"):
            verify(doc)

    def test_pair_witness(self):
        proof = complement_proof([1, 1, 4, 2, 4, 3], 5)
        self.assertEqual(check_complement(proof), 3)
        for pairs in ([[0, 2], [0, 4], [3, 5]], [[0, 2]], [[0, 1], [2, 4], [3, 5]]):
            with self.assertRaises(ValueError):
                check_complement(dict(proof, pairs=pairs))
        corrupt = deepcopy(proof)
        corrupt['exact_optimum'] = 4
        with self.assertRaises(ValueError):
            check_complement(corrupt)

    def test_unpaired_and_half_size(self):
        with self.assertRaises(ValueError):
            complement_proof([1, 2], 6)
        self.assertEqual(check_complement(complement_proof([3, 3], 6)), 1)
