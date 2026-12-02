import csv
import io
import unittest

from sunadmit import Slot, make_trace, measured, reserve_target, simulate


class Contract(unittest.TestCase):
    def test_failure_reboot(self):
        solar = [0]*13 + [10]*9
        rows = [Slot(600+i, v, False) for i,v in enumerate(solar)]
        result = simulate(rows, 'greedy', 100)
        self.assertEqual((result['off_minutes'], result['boots'], result['trips'], result['end_mj']),
                         (9,1,1,46))

    def test_conservation(self):
        trace = make_trace('flicker', 109)
        for policy in ('budget','greedy','fixed'):
            s = simulate(trace,policy,3601)
            self.assertEqual(1800+s['harvest_mj'], s['end_mj'] + s['base_mj'] +
                             s['boots']*40 + s['served']*100 + s['spill_mj'])
            self.assertLessEqual(s['served'],s['requests'])

    def test_causal_prefix(self):
        t = make_trace('flicker',123)
        def ledger(data):
            sink = io.StringIO()
            simulate(data,'budget',log=csv.writer(sink))
            return sink.getvalue().splitlines()
        self.assertEqual(ledger(t[:800]),ledger(t)[:800])

    def test_dataset(self):
        values = measured()
        self.assertEqual(len(values), 1440)
        self.assertEqual(values[0],(1020,179.8))
        self.assertGreater(max(v for _,v in values),1100)
        self.assertGreaterEqual(min(v for _,v in values),0)

    def test_clock_ablation(self):
        self.assertEqual(reserve_target(400, [0]*30, 3600, False), 0)
        self.assertEqual(reserve_target(400, [0]*30, 3600), 120)
        self.assertEqual(reserve_target(1200, [20]*30, 3600),
                         reserve_target(1200, [0], 3600, False))

    def test_initial_energy(self):
        t = [Slot(600, 0, True)]
        self.assertEqual(simulate(t, 'greedy', initial_mj=104)['served'], 1)
        self.assertEqual(simulate(t, 'greedy', initial_mj=103)['served'], 0)
        with self.assertRaises(ValueError):
            simulate(t, 'budget', initial_mj=3601)

    def test_inputs(self):
        with self.assertRaises(ValueError):
            simulate([], 'fixed', 80)
        with self.assertRaises(ValueError):
            simulate([], 'fixed', fixed=2)
        self.assertEqual([s.request for s in make_trace('clear',111)],
                         [s.request for s in make_trace('overcast',111)])


if __name__=='__main__':
    unittest.main()
