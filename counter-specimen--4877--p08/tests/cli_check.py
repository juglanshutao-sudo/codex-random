import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
PRESS=ROOT/'examples/press.json'


def cli(selection, *options, file=PRESS, style='cs-plate'):
    return subprocess.run(['node',ROOT/'counter.mjs',file,style,selection,*options],text=True,capture_output=True)


class Cli(unittest.TestCase):
    def test_descending(self):
        ok=cli('2..-1','--json')
        self.assertEqual(ok.returncode,0,ok.stderr)
        self.assertEqual([r['value'] for r in json.loads(ok.stdout)],[2,1,0,-1])

    def test_invalid_args(self):
        for bad in ['0..256','NaN','2147483648','1:3']:
            with self.subTest(bad=bad):
                r=cli(bad)
                self.assertEqual((r.returncode,r.stdout),(2,''))
                self.assertIn('counter:',r.stderr)

    def test_invalid_files(self):
        for bad in [b'not JSON',b'\xff',b' '*131073,b'{"cs-bad":{"system":"fixed"}}']:
            with tempfile.NamedTemporaryFile() as f:
                f.write(bad)
                f.flush()
                r=cli('1',file=f.name)
                self.assertEqual((r.returncode,r.stdout),(2,''))

    def test_station_audit_keeps_each_original_row(self):
        report=json.loads(cli('1,5,5,9','--audit',style='cs-station').stdout)
        self.assertEqual(report['collisions'][0]['values'],[1,5,9])
        self.assertEqual(report['repeatedRequests'],[{'value':5,'positions':[2,3]}])
        original=json.loads(cli('1,5,5,9','--json',style='cs-station').stdout)
        self.assertEqual(report['rows'],original)

    def test_public_circled_example(self):
        ok=cli('25..28','--json',file=ROOT/'examples/circled-alpha.json',style='cs-circled-alpha')
        self.assertEqual([r['marker'] for r in json.loads(ok.stdout)],['Ⓨ ','Ⓩ ','27 ','28 '])


if __name__=='__main__':
    unittest.main(verbosity=2)
