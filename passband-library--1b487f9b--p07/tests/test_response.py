import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from passband import run

HEADER = ROOT / 'examples/teaching.hdr'


class ResponseTests(unittest.TestCase):
    def test_asymmetry_and_dead_zone(self):
        result = run(HEADER,responses=ROOT / 'examples/asymmetric-response.csv')
        self.assertEqual(result,json.loads((ROOT / 'examples/curve-demo.json').read_text()))
        a, b = (row['bands'] for row in result['spectra'])
        self.assertAlmostEqual(a[0]['value'],(0.21 * 5 + 0.36 * 12.5) / 17.5)
        self.assertEqual(a[0]['status'],'full')
        self.assertEqual(b[0]['valid']['length_fraction'],0.5)
        self.assertAlmostEqual(b[0]['valid']['response_fraction'],2/7)
        self.assertEqual(a[1]['support_nm'], [[478,482],[518,522]])
        self.assertEqual(a[1]['value'], 0.18)
        self.assertEqual(a[1]['valid']['response_fraction'], 0.5)
        self.assertEqual(len(a[1]['sources']),2)

    def test_reject_invalid_curves(self):
        cases = [('500,0\n500,1','递增'),('499,0\n500,-1','负'),
                 ('499,0\n500,0','面积'),('500,1','两个')]
        for data, reason in cases:
            with self.subTest(data=data), tempfile.TemporaryDirectory() as d:
                p=Path(d)/'bad.csv'
                p.write_text('name,wavelength,response,unit\n' +
                             ''.join(f't,{row},nm\n' for row in data.splitlines()))
                with self.assertRaisesRegex(ValueError,reason):
                    run(HEADER,responses=p)

    def test_disconnected_lobes_same_source(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'short.csv'
            p.write_text('name,wavelength,response,unit\nt,477,1,nm\nt,479,0,nm\nt,481,0,nm\nt,483,1,nm\n')
            b=run(HEADER,responses=p)['spectra'][0]['bands'][0]
            self.assertEqual(b['status'],'full')
            self.assertEqual([s['source_band'] for s in b['sources']], [1,1])
            self.assertEqual(b['valid'],{'length_fraction':1,'response_fraction':1})
            self.assertAlmostEqual(b['value'],0.18)
