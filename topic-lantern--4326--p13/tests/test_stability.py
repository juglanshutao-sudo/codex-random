from types import SimpleNamespace
import unittest

import numpy as np

from stability import align, compare


class Matching(unittest.TestCase):
    def test_swapped_topics_and_vocabulary(self):
        a = SimpleNamespace(words=["a","b","c"],h=np.array([[1.,0.,0.],[0.,1.,0.]]),
                            project=lambda r:{"topic":r["ref"]})
        b = SimpleNamespace(words=["extra","b","a"],h=np.array([[0.,1.,0.],[0.,0.,1.]]),
                            project=lambda r:{"topic":r["other"]})
        pairs=align(a,b)
        self.assertEqual([(p["alternative"],p["cosine"],p["top10_jaccard"]) for p in pairs],
                         [(2,1.0,1.0),(1,1.0,1.0)])
        report=compare(a,b,[{"id":"one","ref":1,"other":2},{"id":"two","ref":2,"other":1},
                            {"id":"three","ref":1,"other":None}])
        self.assertEqual(report["top1_agreement"],1)
        self.assertEqual(report["paired_holdout"],2)
        self.assertEqual(report["unassigned_in_either"],1)
        self.assertEqual(report["changed"],[])


if __name__=="__main__":
    unittest.main()
