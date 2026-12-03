from decimal import Decimal as D
from itertools import product
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pier


class NetworkTests(unittest.TestCase):
    def load(self, name):
        return pier.read_case(ROOT / 'examples' / (name + '.json'))

    def test_three_pair_cycle_certificate_and_reverse(self):
        p = self.load("triangle-conflict")
        for reverse in (False, True):
            if reverse:
                rows = pier.unpack(p, "marks").decode().splitlines()
                for i in range(1, len(rows)):
                    fields = rows[i].split(',')
                    rows[i] = ','.join(fields[:4] + fields[6:8] + fields[4:6])
                p['marks'] = pier.content(('\n'.join(rows)+'\n').encode())
            result = pier.audit(p)
            self.assertTrue(all(x['status'] == 'feasible' for x in result['pair_intersections']))
            cycle = result['network']['cycle']
            self.assertEqual(len(cycle), 3)
            for edge, following in zip(cycle, cycle[1:]+cycle[:1]):
                self.assertEqual(edge['end'], following['start'])
            self.assertEqual({e['source']['mark'] for e in cycle}, {'下段','上段','跨段'})
            self.assertEqual(sum(D(e['upper_m']) for e in cycle), D('-.0009'))
            self.assertEqual(D(result['network']['gap_m']), D('.0009'))
            self.assertTrue(all('output_m' not in r for r in result['observations']))

    def test_mixed_rounding_and_indirect_path(self):
        p = self.load("triangle-mixed")
        result = pier.audit(p)
        self.assertEqual([m['step_m'] for m in result['marks']], ['0.0001','0.0001','0.001'])
        self.assertEqual(D(result['network']['gap_m']), D('.0006'))
        # Leave the long edge at millimetre precision. Two finer legs now constrain both bounds.
        raw = pier.unpack(p,'marks').replace(b'2.9514', b'2.9512').replace(b'2.6434', b'2.6428').replace(b'3.5930', b'3.5940')
        p['marks'] = pier.content(raw)
        tested = pier.audit(p)
        self.assertEqual(tested['status'], 'pass')
        span = next(span for span in tested['network']['rise_ranges'] if span['end'] == 'MHW')
        self.assertEqual((D(span['lower_m']), D(span['upper_m'])), (D('1.5938'),D('1.5942')))
        for key, sign in [('upper_path',1), ('reverse_upper_path',-1)]:
            path = span[key]
            self.assertEqual(len(path), 2)
            self.assertEqual(path[0]['end'],path[1]['start'])
            self.assertEqual({e['source']['mark'] for e in path}, {'下段','上段'})
            self.assertEqual(sum(D(e['upper_m']) for e in path)*sign, D(span['upper_m' if sign==1 else 'lower_m']))

    def test_independent_exhaustive_oracle(self):
        # Integer lattice in 0.0001 m. Each datum can move 5 lattice units from its published level.
        # Integer difference bounds admit integer extremal potentials, so enumeration includes both optima.
        candidates = [(y-x,z-y,z-x) for x,y,z in product(range(-5,6),repeat=3)]
        p = self.load("triangle-conflict")
        baseline = pier.unpack(p,'marks').decode()
        for ab,bc,ac in product((-4,0,4), repeat=3):
            def perturbed(nominal, offset):
                return format(D(nominal) + D(offset)/10000, '.4f')
            raw = baseline.replace('2.9514',perturbed('2.951',ab)).replace('2.6434',perturbed('2.643',bc))
            raw = raw.replace('3.5936',perturbed('3.594',ac))
            p['marks'] = pier.content(raw.encode())
            result = pier.audit(p)
            solutions = [k for i,j,k in candidates if abs(i-ab)<=1 and abs(j-bc)<=1 and abs(k-ac)<=1]
            self.assertEqual(result['status']=='pass', bool(solutions), (ab,bc,ac))
            if solutions:
                net = result['network']
                est = {k:D(v) for k,v in net['witness_elevations_m'].items()}
                for mark in result['marks']:
                    error = est[mark['b']] - est[mark['a']] - D(mark['inferred_rise_m'])
                    self.assertLessEqual(abs(error), D(mark['step_m']))
                span = next(r for r in net['rise_ranges'] if r['end']=='MHW')
                self.assertEqual(D(span['lower_m']), D('1.594')+D(min(solutions))/10000)
                self.assertEqual(D(span['upper_m']), D('1.594')+D(max(solutions))/10000)
                self.assertEqual(span['nominal_inside'], min(solutions) <= 0 <= max(solutions))

    def test_historical_pass_rechecked_under_current_constraints(self):
        report = pier.reopen(ROOT / "evidence/v2/triangle-report.json")
        self.assertEqual(report['format'], 'datum-pier/report/3')
        self.assertEqual(report['result']['status'], 'rejected')
        self.assertEqual(D(report['result']['network']['gap_m']), D('.0009'))
