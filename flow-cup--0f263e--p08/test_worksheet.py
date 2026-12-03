import csv
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree as ET

from flow import run

try:
    from pypdf import PdfWriter
    from pypdf.generic import NameObject
except ImportError:
    PdfWriter = None


class RetakeTests(unittest.TestCase):
    def test_reversal_and_worklist_cross_reference(self):
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)/'review'
            sample=run(Path('examples/reversal.csv'),out,2)[0]
            with (out/'retakes.csv').open(encoding='utf-8') as f:
                row,=list(csv.DictReader(f))
            self.assertEqual(row['measurement_lines'],'3 4')
            self.assertEqual(row['tins'],'L25 | L35')
            self.assertIn('30.000 pp',row['evidence'])
            self.assertIn('lines 3 and 4',''.join(ET.parse(out/sample['chart']).getroot().itertext()))
            self.assertEqual((sample['ll_whole'],sample['pl_whole'],sample['pi']),(None,19,None))


@unittest.skipUnless(PdfWriter is not None,'optional pypdf required for FHWA PDF tests')
class FormTests(unittest.TestCase):
    def modified(self, path, fields=None, buttons=None):
        writer=PdfWriter(clone_from='examples/fhwa-1624.pdf')
        if fields:
            writer.update_page_form_field_values(writer.pages[0],fields,auto_regenerate=False)
        groups={f.get_object().get('/T'):f.get_object() for f in writer.root_object['/AcroForm']['/Fields']}
        for name,flag in (buttons or {}).items():
            groups[name][NameObject('/V')] = NameObject(flag)
        with path.open('wb') as f:
            writer.write(f)

    def test_native_roundtrip_and_published_reading(self):
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)/'pdf'
            rec=run(Path('examples/fhwa-1624.pdf'),out,2)[0]
            reread=run(out/'normalized.csv',Path(t)/'csv',2)[0]
            self.assertEqual(rec,reread)
            audit=json.loads((out/'audit.json').read_text())
            form=audit['worksheet']
            self.assertEqual(form['recorded_final_fields']['ws.liquid.LL'],'36.3')
            self.assertAlmostEqual(form['ll_comparison_pp']['ws.liquid.LL'],-0.9269469912,9)
            self.assertEqual(form['trials'][0]['fields']['tare_g'],'ws.liquid.D1')
            self.assertEqual(form['trials'][-1]['normalized_csv_line'],4)
            with (out/'retakes.csv').open(encoding='utf-8') as f:
                row,=list(csv.DictReader(f))
            self.assertEqual((row['measurement_lines'],row['context_lines']),('','2 3 4'))

    def test_pl_raw_fields_and_partial_trial(self):
        with tempfile.TemporaryDirectory() as t:
            tmp=Path(t)
            pdf=tmp/'pl.pdf'
            values={f'ws.plastic.{code}{i}':v for i,wet in [(1,'21.8'),(2,'21.9')]
                    for code,v in [('nb',f'P{i}'),('A',wet),('B','20'),('D','10')]}
            self.modified(pdf,values)
            r=run(pdf,tmp/'ok',2)[0]
            self.assertEqual((r['ll_whole'],r['pl_whole'],r['pi']),(35,19,16))
            values['ws.plastic.nb3']='incomplete'
            self.modified(pdf,values)
            r=run(pdf,tmp/'bad',2)[0]
            self.assertIsNone(r['pi'])
            self.assertIn('MASS_INVALID',r['observations'][-1]['errors'])

    def test_np_and_method_b(self):
        with tempfile.TemporaryDirectory() as t:
            tmp=Path(t)
            pdf=tmp/'selected.pdf'
            self.modified(pdf,buttons={'np':'/NP'})
            r=run(pdf,tmp/'np',2)[0]
            self.assertEqual(r['pi_basis'],'OPERATOR_OBSERVATION')
            self.modified(pdf,buttons={'method':'/B'})
            with self.assertRaisesRegex(ValueError,'Method A'):
                run(pdf,tmp/'method-b',2)
            self.assertFalse((tmp/'method-b').exists())
