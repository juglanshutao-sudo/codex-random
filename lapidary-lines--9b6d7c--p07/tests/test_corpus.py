import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import lapidary

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / 'examples/isicily'


class CorpusTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.out = Path(d.name)/'proof'

    def run_cli(self, record, *args):
        return subprocess.run([sys.executable, str(ROOT/'lapidary.py'), str(CORPUS/f'ISic{record}.xml'),
                               *map(str, args)], capture_output=True, text=True)

    def test_exact_archived_source_bytes(self):
        expected = {'000010':'6d18250f22ac20e917ffaef800e92d01826b60dfa3a51d82b1af651a33c35d50',
                    '000612':'481023e99a3f46dc670fff0f675f0679542a8f01e2e601550116bbfa49c3e907'}
        for record, digest in expected.items():
            self.assertEqual(sha256((CORPUS/f'ISic{record}.xml').read_bytes()).hexdigest(), digest)

    def test_discover_and_select_unlabelled_editions(self):
        result = self.run_cli('000010', '--list-editions')
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = list(csv.DictReader(io.StringIO(result.stdout), delimiter='\t'))
        self.assertEqual([(r['number'],r['subtype'],r['xml_id']) for r in rows],
                         [('1','primary',''),('2','simple-lemmatized','')])
        self.assertEqual(rows[0]['xml_line'],'185')
        self.assertEqual(rows[1]['resp'],'#RC')
        for num in (0,3):
            self.assertEqual(self.run_cli('000010','--edition-number',num,'--out',self.out).returncode,2)
            self.assertFalse(self.out.exists())
        result = self.run_cli('000010','--edition-number',1,'--out',self.out)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Deae · Nemesi', (self.out/'proof.txt').read_text())
        self.assertIn('M(arcus) · Gellius', result.stdout)
        with (self.out/'marks.tsv').open() as f:
            glyphs = [r for r in csv.DictReader(f,delimiter='\t') if r['element']=='g']
        self.assertEqual(len(glyphs), 3)
        self.assertEqual(json.loads(glyphs[0]['attributes'])['ref'], '#interpunct')

    def test_real_greek_certainty_and_role(self):
        result = self.run_cli('000612','--out',self.out)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('[ο]ἱ στρατευσάμενοι',result.stdout)
        self.assertIn('⟨lost 1 char | cert=low⟩ Κανίνιον Νίγρον', result.stdout)
        self.assertEqual(len((self.out/'lines.tsv').read_text().splitlines()),10)
        self.assertEqual(len((self.out/'diagnostics.tsv').read_text().splitlines()),1)

    def test_glyph_without_literal_text_stays_unresolved(self):
        source = self.out.parent/'glyph.xml'
        source.write_text(f'<TEI xmlns="{lapidary.TEI}"><text><body><div type="edition">'
                          '<ab>A<g ref="#interpunct"/>Z</ab></div></body></text></TEI>')
        proof = lapidary.Proof(lapidary.edition_nodes(lapidary.read_xml(source))[0])
        self.assertEqual(lapidary.render(proof.rows[0],'surface'),'A⟪review⟫Z')
        self.assertIn('glyph',proof.diagnostics[0][-1])


if __name__ == '__main__':
    unittest.main()
