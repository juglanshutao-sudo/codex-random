import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from fixture import NESTED, package

ROOT = Path(__file__).resolve().parents[1]
def run(file, box=(0,0,0,80,80,80), *extra):
    return subprocess.run([sys.executable, str(ROOT/'tray_survey.py'), str(file), '--bed',
                           *map(str, box), '--json', *extra], capture_output=True, text=True)

class AuditTests(unittest.TestCase):
    def sample(self, model=NESTED):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        file = Path(td.name) / 'assembly.3mf'
        package(file, model)
        return file

    def test_nested_transform_witness_and_dimensions(self):
        proc = run(self.sample())
        self.assertEqual(proc.returncode, 1, proc.stderr)
        r = json.loads(proc.stdout)
        inst, = r['instances']
        self.assertEqual(inst['bounds_mm'], [[-10,40,0],[10,70,20]])
        self.assertEqual(inst['size_mm'], [20,30,20])
        self.assertEqual(inst['path'], 'build[1]#3/component[1]#2/component[1]#1')
        self.assertEqual(inst['violations'], [{'face':'x_min','excess_mm':10,'vertex':1,'world_mm':[-10,70,0]}])

    def test_official_six_placed_instances(self):
        proc = run(ROOT/'samples/multiple_cylinders.3mf', (0,0,0,62,41,20))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        r = json.loads(proc.stdout)
        self.assertEqual(len(r['instances']), 6)
        self.assertEqual(r['instances'][5]['bounds_mm'][1], [62,40.5948,20])

    def test_closed_boundary_and_tolerance(self):
        file = self.sample()
        self.assertEqual(run(file,(-10,40,0,10,70,20)).returncode, 0)
        self.assertEqual(run(file,(-9.9,40,0,10,70,20)).returncode, 1)
        self.assertEqual(run(file,(-9.9,40,0,10,70,20),'--tolerance','0.11').returncode, 0)

    def test_reject_incomplete_or_uninterpretable_geometry(self):
        faults = [('objectid="2"', 'objectid="3"', 'cycle'), ('objectid="2"', 'objectid="99"', 'unknown'),
                  ('v3="3"', 'v3="99"', 'index'), ('x="2"', 'x="NaN"', 'finite'),
                  ('unit="centimeter"', 'requiredextensions="u" xmlns:u="urn:unknown"', 'extension')]
        for a,b,reason in faults:
            with self.subTest(reason=reason):
                proc=run(self.sample(NESTED.replace(a,b)))
                self.assertEqual(proc.returncode, 2)
                self.assertIn(reason, proc.stderr.lower())

    def test_exclude_unused_vertex_from_extent(self):
        model = NESTED.replace('</vertices>', '<vertex x="900" y="0" z="0"/></vertices>')
        proc = run(self.sample(model), (-10,40,0,10,70,20))
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_inclusive_decimal_tolerance_at_upper_face(self):
        file = self.sample()
        self.assertEqual(run(file,(-10,40,0,10,69.99,20),'--tolerance','0.01').returncode, 0)
        self.assertEqual(run(file,(-10,40,0,10,69.98999,20),'--tolerance','0.01').returncode, 1)
        # Inch coordinates exercise a second decimal scale and exact world-box edge.
        inch = NESTED.replace('centimeter','inch')
        self.assertEqual(run(self.sample(inch),(-30,0,0,25.39,200,60),'--tolerance','0.01').returncode, 0)

    def test_unsupported_encoding_is_input_error(self):
        proc = run(self.sample('<?xml version="1.0" encoding="unsupported-codec"?>'+NESTED))
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn('Traceback', proc.stderr)

    def test_cannot_place_nonmanufacturable_mesh(self):
        proc = run(self.sample(NESTED.replace('name="wedge"','type="other"')))
        self.assertEqual(proc.returncode, 2)
        self.assertIn('other',proc.stderr)
