from copy import deepcopy
import unittest
from lastseat import audit
from verify_radius import verify

class VerifySavedRadius(unittest.TestCase):
    def test_witness_and_forged_variants(self):
        names=("A","B","C");pop=(2,4,4);report,_=audit(names,pop,5)
        self.assertEqual(verify(names,pop,report),6)
        for key,val in (("radius",2),("radius",True),("radius",None),("witness",None)):
            forged=dict(report);forged[key]=val
            with self.assertRaises(ValueError):verify(names,pop,forged)
        changed=deepcopy(report);changed["witness"]["seat_changes"]={}
        with self.assertRaises(ValueError): verify(names,pop,changed)
    def test_single_state_no_routes(self):
        report,_=audit(["X"],[1],3)
        self.assertEqual(verify(["X"],[1],report),0)
