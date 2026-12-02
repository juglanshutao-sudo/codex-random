import unittest
from pathlib import Path

import dbm
from zoneclock import Model, load, replay, search


class Reachability(unittest.TestCase):
    def setUp(self):
        self.data = load(Path(__file__).parent/'examples/handshake.json')
        self.m = Model(self.data)

    def test_rational_witness(self):
        r = search(self.m,'accepted',99)
        self.assertEqual([s['edge'] for s in r['trace']], ['send','receive'])
        self.assertEqual(replay(self.m,r['trace'],'accepted'),r['final_clocks'])
        for times in [('1','3'),('3/2','5/2'),('1.9','1.8'),('2','3.5')]:
            with self.assertRaises(ValueError):
                replay(self.m,[dict(edge=k,time=t) for k,t in zip(('send','receive'),times)],'accepted')

    def test_exhausted_budget_is_unknown(self):
        self.assertEqual(search(self.m,'accepted',1)['status'],'unknown')
        self.assertEqual(search(self.m,'too_late',500)['status'],'unreachable')

    def test_strict_cycle(self):
        z=dbm.future(dbm.point(3),[])
        self.assertIsNone(dbm.intersect(z,[(1,2,(0,False))]))

    def test_start_invariant(self):
        self.data['locations']['idle'].append(['0','age','<',0])
        self.assertEqual(search(Model(self.data),'idle',100)['status'],'unreachable')

    def test_reset_entry(self):
        self.data['locations']['waiting'].append(['0','ack','<',0])
        self.assertIn('send: target invariant after reset',search(Model(self.data),'accepted',99)['blocked_attempts'])

    def test_simultaneous_reset_and_horizon(self):
        path=[dict(edge=k,time=t) for k,t in [('send','3/2'),('retry','7/2'),('send','5'),('receive','13/2')]]
        self.assertEqual(replay(self.m,path,'accepted')['age'],'3')
        self.data['horizon']=6
        with self.assertRaises(ValueError):
            replay(Model(self.data),path,'accepted')

    def test_zero_time_and_validation(self):
        self.data['horizon']=0
        self.assertEqual(search(Model(self.data),'idle',1)['trace'],[])
        self.assertEqual(search(Model(self.data),'waiting',5)['status'],'unreachable')
        self.data['edges'][0]['reset']=['@time']
        with self.assertRaises(ValueError):
            Model(self.data)
