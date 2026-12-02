import unittest
import numpy as np
from rank import fit, components, pair_credit, read_league

class ModelTests(unittest.TestCase):
    def test_two_players_plus_isolate(self):
        wins = np.array([[0, 3, 0], [0, 0, 0], [0, 0, 0]])
        score, rate = fit(wins, 1)
        np.testing.assert_allclose(score, [.6462698010514261,-.6462698010514261,0], atol=1e-8)
        np.testing.assert_allclose(rate, [.8,.2,.5])
        self.assertEqual(components(wins).tolist(), [0,0,1])

    def test_no_edges_tie(self):
        score, _ = fit(np.zeros((4,4)), 1)
        self.assertEqual(pair_credit(np.arange(4),score).mean(), 0.5)

    def test_invalid_inputs(self):
        for obj in [{}, {"players":["a","a"],"series":[]},
                    {"players":["a","b"],"series":[["a","b",-1]]},
                    {"players":["a","b"],"series":[["a","c",1]]},
                    {"players":["a","b"],"series":[["a","a",1]]}]:
            with self.assertRaises(ValueError):
                read_league(obj)

    def test_records_aggregate(self):
        _, w = read_league({"players":["b","a","c"],"series":[["a","b",2],["a","b",1]]})
        self.assertEqual(w[1,0],3)
        self.assertEqual(w.sum(),3)
