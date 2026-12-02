"""Exercise the shipping entry point and parse the actual delivered bundle."""
import csv
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

BASE = Path(__file__).resolve().parents[1]
EX = BASE / 'examples'


class Placements(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.temp = Path(tmp.name)
        self.profile = json.loads((EX / 'profile.json').read_text())

    def cli(self, source=None, output=None, success=True):
        conf = self.temp / 'profile.json'
        conf.write_text(json.dumps(self.profile))
        args = [sys.executable, str(BASE / 'turntable.py'), str(source or EX / 'mm.csv'), str(conf)]
        if output is not None:
            args.extend(['--out', str(output)])
        result = subprocess.run(args, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0 if success else 2, result.stderr)
        return result

    def read_cpl(self, source=None, name='delivery'):
        out = self.temp / name
        self.cli(source, out)
        with (out / 'cpl.csv').open(newline='') as stream:
            reader = csv.DictReader(stream)
            self.assertEqual(reader.fieldnames, ['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
            return {r['Designator']: (float(r['Mid X']), float(r['Mid Y']), r['Layer'], float(r['Rotation']))
                    for r in reader}

    def test_issue_pair_triangle_and_noncommutative_offset(self):
        self.assertEqual(self.read_cpl(), {'R1': (3, 5, 'Top', 10), 'R2': (7, 5, 'Bottom', 350),
                                           'D3': (6, 11, 'Bottom', 52.5)})
        report = json.loads((self.temp / 'delivery/trace.json').read_text())
        self.assertEqual(report, json.loads(self.cli().stdout))
        self.assertEqual(report['placements'][0]['rule_type'], 'package')

    def test_mirror_and_origin(self):
        self.profile.update(bottom_negate_x=True, origin_mm=[2, 4], position_view='component')
        self.assertEqual(self.read_cpl(EX / 'mm-negated.csv'), {
            'R1': (1, 1, 'Top', 10), 'R2': (-5, 1, 'Bottom', 350), 'D3': (-4, 7, 'Bottom', 52.5)})

    def test_override_and_top_angle(self):
        self.profile.update(reference_offsets_deg={'D3': -12.5, 'Unused': 5}, angle_view='top')
        report = json.loads(self.cli().stdout)
        self.assertEqual(report['unmatched_reference_rules'], ['Unused'])
        self.assertEqual(report['placements'][0]['rule_key'], 'D3')
        self.assertEqual(self.read_cpl()['D3'], (6, 11, 'Bottom', 50))

    def test_inch_export_tolerance(self):
        mm = self.read_cpl(name='mm')
        self.profile['input_units'] = 'in'
        for key, row in self.read_cpl(EX / 'inch.csv', 'inch').items():
            for value, exact in zip(row[:2], mm[key][:2]):
                self.assertAlmostEqual(value, exact, delta=0.000014)
            self.assertEqual(row[2:], mm[key][2:])

    def test_invalid_rows_leave_no_bundle(self):
        source, out = self.temp / 'bad.csv', self.temp / 'delivery'
        header = (EX / 'mm.csv').read_text().splitlines()[0] + '\n'
        first = 'R1,r,R,1,2,10,top\n'
        problems = ['r1,r,R,3,1,0,bottom', ',r,R,1,2,7,top', 'R2,r,R,1,2,7,middle',
                    'R2,r,R,inf,2,7,top', 'R2,r,R,1,2', 'R2,r,R,1,2,7,top,extra']
        for bad in problems:
            with self.subTest(bad=bad):
                source.write_text(header + first + bad + '\n')
                self.cli(source, out, success=False)
                self.assertFalse(out.exists())
        for bad_input in (header, header.replace('Rot,', ''), header.strip() + ',Ref\n'):
            source.write_text(bad_input)
            self.cli(source, out, success=False)

    def test_invalid_config_and_existing_output(self):
        out = self.temp / 'saved'
        out.mkdir()
        (out / 'cpl.csv').write_text('prior')
        self.cli(output=out, success=False)
        self.assertEqual((out / 'cpl.csv').read_text(), 'prior')
        for key, value in [('input_units', 'cm'), ('bottom_negate_x', 1), ('origin_mm', [2]),
                           ('angle_view', 'back'), ('package_offsets_deg', {'R': False}),
                           ('position_view', []), ('unknown', '')]:
            with self.subTest(key=key):
                self.profile = json.loads((EX / 'profile.json').read_text())
                self.profile[key] = value
                self.cli(success=False)

    def test_angle_wrap_and_quoted_package(self):
        source = self.temp / 'quoted.csv'
        source.write_text('Ref,Package,PosX,PosY,Rot,Side\nD1,"a,b",1,0,-0.0000001,top\n', encoding='utf-8-sig')
        self.assertEqual(self.read_cpl(source)['D1'], (1, 0, 'Top', 0))

    @unittest.skipUnless(shutil.which('kicad-cli'), 'regeneration requires KiCad CLI')
    def test_native_regeneration(self):
        subprocess.run(['sh', str(EX / 'export_native.sh'), str(self.temp)], check=True, capture_output=True)
        for name in ['mm', 'mm-negated', 'inch']:
            def parsed(parent):
                return list(csv.reader(io.StringIO((parent / (name + '.csv')).read_text())))
            self.assertEqual(parsed(EX), parsed(self.temp))


if __name__ == '__main__':
    unittest.main()
