import csv
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import unicodedata as ud

import lapidary as ll

ROOT = Path(__file__).resolve().parents[1]
TEI = f'<TEI xmlns="{ll.TEI}"><text><body>'
END = '</body></text></TEI>'


class ProjectionTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        self.dir = Path(self.d.name)
        self.xml = self.dir / 'test.xml'

    def setup_xml(self, body):
        self.xml.write_text(TEI + body + END, encoding='utf-8')

    def project(self, content):
        self.setup_xml('<div type="edition"><ab>' + content + '</ab></div>')
        edition, = ll.edition_nodes(ll.read_xml(self.xml))
        return ll.Proof(edition)

    def cli(self, path, *args):
        return subprocess.run([sys.executable, str(ROOT / 'lapidary.py'), str(path),
                               '--out', str(self.dir / 'out'), *args], text=True,
                              capture_output=True, env={**os.environ, 'PYTHONUTF8': '1'})

    def test_guide_segmented(self):
        p = self.project('<lb n="2"/><w><supplied reason="lost">diui</supplied></w> '
                         '<name><supplied reason="lost">Tra</supplied>iani</name>!')
        self.assertEqual(ll.render(p.rows[0], 'editor'), '[diui Tra]iani!')
        self.assertEqual(ll.render(p.rows[0], 'surface'), '◇iani!')
        self.assertEqual(len(p.rows[0].marks), 2)

    def test_corpus_short_sequence(self):
        result = self.cli(ROOT / 'examples/irt27-excerpt.xml')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('◇p VI cos IIII', result.stdout)
        self.assertIn('[im]p(eratori) VI co(n)s(uli) IIII', result.stdout)

    def test_lines_within_supplement_and_empty_line(self):
        p = self.project('<lb n="4"/><supplied reason="lost" cert="low">x<lb n="5"/>y'
                         '</supplied>z<lb n="6"/><lb n="7"/>q')
        self.assertEqual([ll.render(r, 'editor') for r in p.rows], ['[x(?)]', '[y(?)]z', '', 'q'])
        self.assertEqual([r.label for r in p.rows], ['4', '5', '6', '7'])
        self.assertEqual(next(iter(p.rows[0].marks)), next(iter(p.rows[1].marks)))

    def test_mixed_expan_and_xml_entity(self):
        p = self.project('<lb/><expan>a<ex>b&#99;</ex>d</expan>!')
        self.assertEqual(ll.render(p.rows[0], 'surface'), 'ad!')
        self.assertEqual(ll.render(p.rows[0], 'editor'), 'a(bc)d!')

    def test_combining_marks_and_existing_dot(self):
        p = self.project('<lb/>ρ<unclear>όν̣</unclear>!')
        val = ud.normalize('NFD', ll.render(p.rows[0], 'surface'))
        self.assertEqual(val, ud.normalize('NFD', 'ρό̣ν̣!'))

    def test_explicit_choice(self):
        p = self.project('<choice><expan>R<ex>oa</ex>d</expan><abbr>Rd</abbr></choice>.')
        self.assertEqual(ll.render(p.rows[0], 'surface'), 'Rd.')
        self.assertEqual(ll.render(p.rows[0], 'editor'), 'R(oa)d.')

    def test_foreign_tag_and_gap_failure_have_source(self):
        p = self.project('<lb n="5"/>\na<x:ex xmlns:x="other">PRIVATE</x:ex>b'
                         '<gap reason="lost" quantity="4" extent="unknown" unit="character"/>')
        self.assertEqual(len(p.diagnostics), 2)
        self.assertEqual(ll.render(p.rows[0], 'surface'), 'a⟪review⟫b⟪review⟫')
        self.assertEqual(p.diagnostics[0][:4], (1, 'edition', '5', 2))
        self.assertIn('{other}ex[1]', p.diagnostics[0][4])

    def test_quantities_do_not_change_row_count(self):
        p = self.project('<lb n="1"/><gap reason="lost" unit="line" quantity="3" precision="low"/>'
                         '<gap reason="lost" unit="character" extent="unknown"/>')
        self.assertEqual(len(p.rows), 1)
        self.assertEqual(ll.render(p.rows[0], 'surface'), '⟨lost ≈3 line⟩⟨lost ? char⟩')

    def test_select_edition(self):
        self.setup_xml('<div type="edition" xml:id="one"><ab>X</ab></div>'
                       '<div type="edition" xml:id="two"><ab>Y</ab></div>')
        self.assertEqual(self.cli(self.xml).returncode, 2)
        self.assertFalse((self.dir / 'out').exists())
        self.assertEqual(self.cli(self.xml, '--edition', 'two').returncode, 0)

    def test_malformed_and_wrong_namespace_and_doctype(self):
        for xml in ['<TEI>', '<TEI/>', '<!DOCTYPE TEI><TEI/>']:
            self.xml.write_text(xml)
            self.assertEqual(self.cli(self.xml).returncode, 2)
            self.assertFalse((self.dir / 'out').exists())

    def test_existing_out_preserved(self):
        (self.dir / 'out').mkdir()
        (self.dir / 'out' / 'marker').write_text('keep')
        self.assertEqual(self.cli(ROOT / 'examples/harbour.xml').returncode, 2)
        self.assertEqual([p.name for p in (self.dir / 'out').iterdir()], ['marker'])

    def test_incomplete_exports_diagnostics_and_returns_one(self):
        result = self.cli(ROOT / 'examples/needs-review.xml')
        self.assertEqual(result.returncode, 1)
        with (self.dir / 'out' / 'diagnostics.tsv').open() as f:
            rows = list(csv.DictReader(f, delimiter='\t'))
        self.assertEqual([(r['line'], r['xml_line']) for r in rows], [('7', '2'), ('8', '3')])

    def test_demo_matches_all_reopened_files(self):
        result = self.cli(ROOT / 'examples/harbour.xml')
        self.assertEqual(result.returncode, 0, result.stderr)
        dest = self.dir / 'out'
        self.assertEqual(result.stdout, (dest / 'proof.txt').read_text())
        for file in sorted((ROOT / 'evidence/harbour').iterdir()):
            self.assertEqual((dest / file.name).read_bytes(), file.read_bytes(), file.name)
        marks = list(csv.DictReader(io.StringIO((dest / 'marks.tsv').read_text()), delimiter='\t'))
        restorations = [r for r in marks if r['element'] == 'supplied']
        self.assertEqual([(r['line'], r['content']) for r in restorations], [('2', 'PRO'), ('2', 'MAR'), ('α', 'ΘΕΩΙ')])
        self.assertEqual(len({r['path'] for r in restorations}), 3)


if __name__ == '__main__':
    unittest.main()
