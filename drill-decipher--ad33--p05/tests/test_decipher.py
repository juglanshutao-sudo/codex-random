import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from decipher import D, InputError, analyze, read_drill

EX = ROOT / 'examples'


def cfg(name='measured'):
    return json.loads((EX/(name+'.json')).read_text())


def fixture(data=None, settings=None):
    text = (EX/'legacy.drl').read_text() if data is None else data
    return analyze(read_drill(text),cfg() if settings is None else settings)


class Geometry(unittest.TestCase):
    def test_accept_and_explain_excluded(self):
        r=fixture()
        self.assertEqual(r['status'],'unique_geometry')
        self.assertEqual(r['survivors'],['G001'])
        self.assertEqual(r['groups']['G002']['checks'][0]['error_mm'],'0.9')
        self.assertIn('超公差',r['candidates'][1]['reasons'][0])
        self.assertEqual(r['groups']['G001']['holes'][2],(9,1,D('2'),D('3'),D('0.8')))

    def test_reference_outcomes(self):
        for name,state,num in [('no-reference','unverified',2),('wide-tolerance','ambiguous',2),
                               ('disagreement','inconsistent',0)]:
            with self.subTest(name=name):
                r=fixture(settings=cfg(name))
                self.assertEqual((r['status'],len(r['survivors'])),(state,num))

    def test_pcbnew_coordinates_and_equivalence(self):
        r=fixture((EX/'pcbnew-inch.drl').read_text(),cfg('pcbnew-inch'))
        g=r['groups']['G001']
        self.assertEqual(g['holes'][0],(11,1,D('40.132'),D('-34.544'),D('0.508')))
        self.assertEqual(g['checks'][0]['actual_mm'],'88.9')
        self.assertEqual(len(g['candidates']),4)
        self.assertEqual(len(r['candidates']),8)
        self.assertTrue(any(s['key']=='decimal' and s['line']==2 for s in r['declarations']))

    def test_tag_semantics_and_right_padding(self):
        text='METRIC,LZ,00.000\nT01C.5\nT01\nX12Y-1\nX13\nM30'
        c={'units':['mm'],'formats':[[2,3],[3,2]],'pads':['left','right']}
        g=fixture(text,c)['groups']['G001']
        self.assertEqual(g['holes'][0][2:4],(D(12),D(-10)))
        self.assertEqual(g['candidates'],['C002'])
        c['header_zero_means']='omitted'
        g=fixture(text,c)['groups']['G001']
        self.assertEqual(g['holes'][0][2:4],(D('.012'),D('-.001')))
        self.assertEqual(g['candidates'],['C001'])

    def test_width_and_file_format(self):
        text=';FILE_FORMAT=2:3\nT01C.1\nT01\nX123456Y1\n'
        r=fixture(text,dict(units=['mm'],formats=[[2,3],[3,3]],pads=['left']))
        self.assertEqual(r['status'],'inconsistent')
        self.assertIn('行 4',r['candidates'][0]['reasons'][0])
        self.assertIn('位数',r['candidates'][1]['reasons'][0])

    def test_units_scale_tool_as_well_as_coordinates(self):
        text='T01C.5\nT01\nX0Y0\nX0001Y0'
        c=dict(units=['mm','inch'],formats=[[2,2]],pads=['left'],references=[
            dict(kind='span_x',mm='.254',tolerance_mm='0',source='test')])
        r=fixture(text,c)
        self.assertEqual(r['survivors'],['G002'])
        self.assertEqual(r['groups']['G002']['holes'][0][4],D('12.7'))

    def test_multiple_witnesses_all_required(self):
        c=cfg()
        c['references'].append(dict(kind='span_y',mm='0.2',tolerance_mm='0',source='counterexample'))
        r=fixture(settings=c)
        self.assertEqual(r['status'],'inconsistent')
        self.assertEqual([v['passed'] for v in r['groups']['G001']['checks']],[True,False])

    def test_diagonal_compare_by_squared_distance(self):
        c=dict(units=['mm'],formats=[[1,1]],pads=['none'],references=[
            dict(kind='distance',lines=[3,4],mm='1.414213562373095048',tolerance_mm='0',source='edge')])
        r=fixture('T01C.1\nT01\nX0.Y0.\nX1.Y1.',c)
        self.assertEqual(r['status'],'inconsistent')
        self.assertTrue(r['groups']['G001']['checks'][0]['actual_mm'].startswith('1.41421356'))

    def test_incomplete_state_and_unsupported(self):
        for cmd in ('G91','G00X1Y2','X1Y2G85X3Y4','R2X2','ICI,ON','X1Z2','T02','INCH'):
            with self.subTest(command=cmd):
                with self.assertRaisesRegex(InputError,'行 5'):
                    read_drill('METRIC\nT01C.1\nT01\nX1Y1\n'+cmd+'\nX2Y2')
        with self.assertRaisesRegex(InputError,'行 3'):
            read_drill('T01C.4\nT01\nY123')

    def test_invalid_reference(self):
        for field,val in [('lines',[1,7]),('mm','NaN'),('tolerance_mm',-1),('source','')]:
            c=cfg()
            c['references'][0][field]=val
            with self.assertRaises(InputError):
                fixture(settings=c)


class Command(unittest.TestCase):
    def invoke(self, out, file='legacy.drl', config='measured.json'):
        return subprocess.run([sys.executable,'-B',str(ROOT/'decipher.py'),str(EX/file),str(EX/config),
                               '--out',str(out)],cwd=out.parent,capture_output=True,text=True)

    def test_complete_external_directory_run(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)/'result'
            cmd=self.invoke(out)
            self.assertEqual(cmd.returncode,0,cmd.stderr)
            result=json.loads((out/'report.json').read_text())
            with (out/'candidates.csv').open() as f:
                self.assertEqual(len(list(csv.DictReader(f))),2)
            for group in result['groups'].values():
                with (out/group['coords']).open() as f:
                    self.assertEqual(len(list(csv.DictReader(f))),3)
                tree=ET.parse(out/group['svg'])
                labels=[el.text for el in tree.iter('{http://www.w3.org/2000/svg}text')]
                self.assertTrue({'L7','L8'}<=set(labels))
            before=(out/'report.json').read_bytes()
            self.assertEqual(self.invoke(out).returncode,2)
            self.assertEqual((out/'report.json').read_bytes(),before)

    def test_unsupported_files_have_no_partial_geometry(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)/'result'
            cmd=self.invoke(out,'unsupported.drl')
            self.assertEqual(cmd.returncode,2)
            self.assertIn('行 7',cmd.stderr)
            self.assertEqual([p.name for p in out.iterdir()],['report.json'])
            self.assertEqual(json.loads((out/'report.json').read_text())['status'],'input_error')


if __name__=='__main__':
    unittest.main()
