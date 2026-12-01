import csv
import io
import unittest

from sunadmit import Slot, make_trace, measured, simulate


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

    def test_inputs(self):
        with self.assertRaises(ValueError):
            simulate([], 'fixed', 80)
        with self.assertRaises(ValueError):
            simulate([], 'fixed', fixed=2)
        self.assertEqual([s.request for s in make_trace('clear',111)],
                         [s.request for s in make_trace('overcast',111)])


if __name__=='__main__':
    unittest.main()
