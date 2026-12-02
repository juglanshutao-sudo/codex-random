import copy
from pathlib import Path
import unittest

from zoneclock import Model, check_reachable_report, load, search, verify_cover


class Certificates(unittest.TestCase):
    def setUp(self):
        self.model = Model(load(Path(__file__).parent/'examples/handshake.json'))

    def test_values_and_clock_set(self):
        goal='accepted'
        report=search(self.model,goal,100)
        actual=report['final_clocks']
        for bad in ({'@time':'666'}, {**actual, 'age':'0'}, {**actual, 'ack':1.25},
                    {**actual, 'unknown':'0'}):
            with self.assertRaises(ValueError):
                check_reachable_report(self.model,{**report, 'final_clocks':bad},goal)
        actual['ack']='10/8'
        self.assertEqual(check_reachable_report(self.model,report,goal)['status'],'verified')

    def test_induction_and_tampering(self):
        goal='too_late'
        report=search(self.model,goal,100,True)
        self.assertEqual(verify_cover(self.model,report,goal)['zones_checked'],8)
        for loc in ('idle','waiting','accepted'):
            bad=copy.deepcopy(report)
            bad['cover'][loc]=[]
            with self.assertRaisesRegex(ValueError,'cover fails'):
                verify_cover(self.model,bad,goal)
        bad=copy.deepcopy(report)
        bad['cover']['idle'][0][0][0]=[0,False]
        with self.assertRaisesRegex(ValueError,'closed matrices'):
            verify_cover(self.model,bad,goal)

    def test_empty_start_certificate(self):
        data=load(Path(__file__).parent/'examples/handshake.json')
        data['locations']['idle']=[['0','age','<',0]]
        m=Model(data)
        report=search(m,'idle',100,True)
        self.assertEqual(verify_cover(m,report,'idle')['zones_checked'],0)
