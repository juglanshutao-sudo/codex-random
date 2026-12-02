import hashlib
import io
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
REAL = ROOT / 'examples/chaucer.xml'

def fixture(body, decl='parallel-segmentation', wits=None):
    if wits is None:
        wits = '<listWit xml:id="AB"><witness xml:id="A">First</witness><witness xml:id="B">Second</witness></listWit><witness xml:id="C">Third</witness>'
    return f'<TEI xmlns="http://www.tei-c.org/ns/1.0"><teiHeader><fileDesc><sourceDesc><listWit>{wits}</listWit></sourceDesc></fileDesc><encodingDesc><variantEncoding method="{decl}" location="internal"/></encodingDesc></teiHeader><text><body>{body}</body></text></TEI>'

class Folio(unittest.TestCase):
    def run_cli(self, cmd, source, *args):
        with tempfile.TemporaryDirectory(dir=ROOT / 'evidence') as tmp:
            if isinstance(source, str):
                p = Path(tmp) / 'sample.xml'
                p.write_text(source)
            else:
                p = source
            return subprocess.run([sys.executable, str(ROOT/'variant_folio.py'), cmd, str(p), *args], capture_output=True, text=True)

    def test_chaucer_all_four(self):
        r = self.run_cli('audit',REAL)
        self.assertEqual(r.returncode, 0, r.stderr)
        j = json.loads(r.stdout)
        self.assertEqual(j['source']['sha256'], hashlib.sha256(REAL.read_bytes()).hexdigest())
        self.assertEqual(j['texts'], dict(El='Experience though noon Auctorite', Hg='Experience thogh noon Auctorite', La='Experiment thouh none auctorite', Ra2='Eryment though none auctorite'))
        self.assertEqual(j['diagnostics'], [])
        src = etree.parse(str(REAL)).getroot()
        for row in j['matrix']:
            self.assertEqual(src.find(row['source']['path']).get('{http://www.w3.org/XML/1998/namespace}id'), row['locus'])
            for cell in row['cells'].values():
                self.assertIn('#', src.find(cell['selected']['path']).get('wit'))

    def test_branch_reachability_and_missing_omission(self):
        xml = fixture('<p>a<app xml:id="outer"><rdg wit="#C">z</rdg><rdg><app xml:id="inner"><rdg wit="#A">x</rdg><rdg wit="#B"/></app></rdg></app>b<app xml:id="end"><rdg wit="#AB">!</rdg></app>.</p>')
        j = json.loads(self.run_cli('audit', xml).stdout)
        self.assertEqual(j['texts'], {'A':'axb!.','B':'ab!.','C':'azb⟦missing:end⟧.'})
        self.assertEqual([row['locus'] for row in j['matrix']], ['outer','inner','end'])
        self.assertEqual(j['matrix'][1]['cells']['C']['status'], 'inactive')
        self.assertEqual(j['matrix'][1]['cells']['B']['status'], 'omission')

    def test_hidden_normalization_cannot_assign_a_parent_reading(self):
        body = ('<p><app xml:id="outer"><rdg><choice><orig>old</orig><reg>'
                '<app xml:id="hidden"><rdg wit="#B">hidden B</rdg></app>'
                '</reg></choice></rdg><rdg wit="#B">B text</rdg></app></p>')
        result = self.run_cli('audit', fixture(body), '-w', 'B', '--strict')
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data['texts']['B'], 'B text')
        self.assertEqual(data['matrix'][1]['cells']['B']['status'], 'inactive')

    def test_ambiguity_and_negative_lemma(self):
        xml = fixture('<p><app xml:id="x"><lem>base</lem><rdgGrp><rdg wit="#A #Z">a</rdg><rdg wit="#A">b</rdg></rdgGrp></app></p>')
        r = self.run_cli('audit', xml, '--policy','negative','--strict')
        self.assertEqual(r.returncode, 1, r.stderr)
        j = json.loads(r.stdout)
        self.assertEqual(j['texts']['A'],'⟦ambiguous:x⟧')
        self.assertEqual(j['texts']['B'],'base')
        self.assertEqual(j['matrix'][0]['cells']['B']['status'],'implicit-lemma')
        self.assertEqual({d['code'] for d in j['diagnostics']},{'unknown-witness','ambiguous'})
        p = self.run_cli('read',xml,'B')
        self.assertEqual(p.stdout,'⟦missing:x⟧\n')
        self.assertIn('missing',p.stderr)

    def test_markup_boundaries_and_rows(self):
        xml = fixture('<p>Un<hi>break</hi>able<note>private</note>. <choice><orig>olde</orig><reg>old</reg></choice></p><l>East<lb/>West</l><p>x<app><lem wit="#A">a</lem><rdg wit="#B #C">b</rdg></app>y</p>')
        r = self.run_cli('read',xml,'A')
        self.assertEqual(r.stdout,'Unbreakable. olde\nEast\nWest\nxay\n')
        r = self.run_cli('table',xml,'-w','A','-w','C')
        rows = list(csv.DictReader(io.StringIO(r.stdout),delimiter='\t'))
        self.assertEqual((rows[0]['A'], rows[0]['C']),('a','b'))
        self.assertEqual(rows[0]['C.status'],'explicit')
        self.assertIn('path',rows[0])

    def test_pairwise_comparison_preserves_coverage_and_real_omissions(self):
        body = ('<app xml:id="one"><rdg wit="#A">x</rdg><rdg wit="#B"/></app>'
                '<app xml:id="two"><rdg wit="#A">y</rdg></app>'
                '<app xml:id="three"><rdg wit="#AB">z</rdg></app>'
                '<app xml:id="four"><rdg wit="#AB"><app xml:id="inner">'
                '<rdg wit="#A">x</rdg></app></rdg></app>')
        r = self.run_cli('compare', fixture(body), 'A', 'B')
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data['counts'], {'agreement': 1, 'variant': 1, 'unresolved': 3, 'inactive': 0})
        self.assertEqual(data['rows'][0]['right']['status'], 'omission')
        self.assertEqual(data['rows'][3]['class'], 'unresolved')

    def test_invalid_method_and_xml_and_selection(self):
        for xml in ('<wrong/>','<TEI>',fixture('<p/>','location-referenced'),fixture('<p><app from="#s"/></p>'),fixture('<p><lacunaStart/></p>')):
            r = self.run_cli('audit',xml)
            self.assertEqual(r.returncode,2)
            self.assertNotIn('Traceback',r.stderr)
        self.assertEqual(self.run_cli('read',REAL,'TYPO').returncode,2)
        self.assertIn('Ellesmere',self.run_cli('witnesses',REAL).stdout)
