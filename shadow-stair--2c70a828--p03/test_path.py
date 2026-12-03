import json
import unittest
from copy import deepcopy

from path_certificate import path_certificate
from verify_path import verify


class PathTests(unittest.TestCase):
    def test_literal_checks(self):
        for n in [4, 5, 6, 7, 11, 14, 31]:
            verified = verify(json.loads(json.dumps(path_certificate(n))))
            self.assertEqual(verified["minimum_distance"], n - 3)

    def test_false_claims_and_invalid_path(self):
        doc = json.loads(json.dumps(path_certificate(7)))
        for key, bad in [("edge_count", 14), ("minimum_shadow", 5),
                         ("nearest_distance", 3), ("distance_if_vertex_omitted", [4]*7),
                         ("replacements", []), ("missing_edges", [[1, 2]]*6)]:
            corrupt = deepcopy(doc)
            corrupt[key] = bad
            with self.assertRaises(ValueError):
                verify(corrupt)
        for n in [3, 129]:
            with self.assertRaises(ValueError):
                path_certificate(n)
