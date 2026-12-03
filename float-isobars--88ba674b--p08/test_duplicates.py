import unittest
import numpy as np
from isobars import Series


class DuplicatePressure(unittest.TestCase):
    def test_same_value_with_an_alternate_contiguous_pair(self):
        rows = [(99,20,'1','1'),(None,20,'1','1'),(99,20,'1','1'),(101,24,'1','1')]
        result = Series(rows, '1', np.float32).sample(100,20)
        self.assertEqual((result['status'], result['value'], result['selected_levels']), ('linear',22,[2,3]))
        rows[2] = (99,21,'1','1')
        self.assertEqual(Series(rows,'1',np.float32).sample(100,20)['status'], 'pressure_conflict')
