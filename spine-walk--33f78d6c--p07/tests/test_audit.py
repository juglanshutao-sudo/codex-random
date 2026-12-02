import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from spine_walk import audit, entry_report
from examples.editor_roundtrip import edit

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / 'examples/childrens-literature.epub'
NAV = 'EPUB/nav.xhtml'
OPF = 'EPUB/package.opf'
DOC = 'EPUB/s04.xhtml'


class Workflow(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'book.epub'

    def copy(self, replacements=None, renames=None, removed=()):
        replacements = replacements or {}
        renames = renames or {}
        with ZipFile(SAMPLE) as src, ZipFile(self.path, 'w') as dst:
            for name in src.namelist():
                if name in removed:
                    continue
                data = src.read(name)
                for before, after in replacements.get(name, []):
                    self.assertIn(before, data)
                    data = data.replace(before, after)
                dst.writestr(renames.get(name, name), data)
        return audit(self.path)

    def codes(self, report):
        return {i['code'] for g in [report, *report['renditions']] for i in g['issues']}

    def test_clean_public_book(self):
        r = audit(SAMPLE)
        self.assertEqual(r['summary'], dict(renditions=1, spine=3, toc=22, reachable=22, errors=0, warnings=0, unchecked=0))
        g = r['renditions'][0]
        self.assertEqual([s['toc_hits'] for s in g['spine']], [0, 0, 22])
        self.assertEqual(g['toc'][1]['label'], 'BIBLIOGRAPHY')

    def test_editor_round_trip_through_cli(self):
        edit(SAMPLE, self.path)
        def cli(path):
            p = subprocess.run([sys.executable, ROOT/'spine_walk.py', path, '--json'], capture_output=True, check=False)
            return p.returncode, json.loads(p.stdout)
        status, report = cli(self.path)
        self.assertEqual(status, 1)
        issue = report['renditions'][0]['issues'][0]
        self.assertEqual((issue['source'], issue['code'], issue['location'], issue['target']),
                         (NAV, 'MISSING_ID', 'toc[2] BIBLIOGRAPHY', DOC))
        fixed = self.path.with_name('fixed.epub')
        edit(self.path, fixed, repair=True)
        self.assertEqual(cli(fixed)[1]['summary'], cli(SAMPLE)[1]['summary'])
        self.assertEqual(cli(fixed)[0], 0)

    def test_resolve_different_bases_and_percent_encoding(self):
        new = 'Text/卷 一.xhtml'
        r = self.copy({
            OPF: [(b'nav.xhtml', b'toc/n.xhtml'), (b's04.xhtml', b'../Text/%E5%8D%B7%20%E4%B8%80.xhtml')],
            NAV: [(b's04.xhtml#', b'../../Text/%E5%8D%B7%20%E4%B8%80.xhtml#'), (b'pgepubid00495', b'%62ib')],
            DOC: [(b'id="pgepubid00495"', b'id="bib"')],
        }, {DOC: new, NAV: 'EPUB/toc/n.xhtml'})
        self.assertEqual(r['summary']['reachable'], 22)
        self.assertEqual(r['summary']['errors'], 0)
        self.assertEqual(r['renditions'][0]['toc'][1]['path'], new)

    def test_rootfile_encoded_and_multi_rendition(self):
        r = self.copy({'META-INF/container.xml': [(b'EPUB/package.opf', b'EPUB/My%20package.opf'),
            (b'</rootfiles>', b'<rootfile full-path="absent.opf" media-type="application/oebps-package+xml"/></rootfiles>')]},
            {OPF: 'EPUB/My package.opf'})
        self.assertEqual(r['summary']['renditions'], 2)
        self.assertEqual(r['summary']['reachable'], 22)
        self.assertIn('MISSING_FILE', self.codes(r))

    def test_missing_offspine_and_bad_idref(self):
        cases = [
            ({OPF: [(b'idref="s04"', b'idref="typo"')]}, (), {'OFF_SPINE', 'BROKEN_IDREF'}),
            ({}, (DOC,), {'MISSING_FILE'}),
            ({OPF: [(b'href="s04.xhtml"', b'href="s03.xhtml"')]}, (), {'UNLISTED_TARGET', 'MISSING_FILE'}),
            ({DOC: [(b'id="pgepubid00498"', b'id="pgepubid00495"')]}, (), {'AMBIGUOUS_ID', 'MISSING_ID'}),
        ]
        for replacements, removed, expected in cases:
            with self.subTest(expected=expected):
                self.assertTrue(expected <= self.codes(self.copy(replacements, removed=removed)))

    def test_only_toc_and_reading_order(self):
        rep = {NAV: [(b's04.xhtml#pgepubid00492', b's04.xhtml#pgepubid00498'),
                     (b'</body>', b'<nav epub:type="landmarks"><ol><li><a href="bad">Ignore</a></li></ol></nav></body>')],
               OPF: [(b'idref="cover"', b'idref="cover" linear="no"')]}
        r = self.copy(rep)
        self.assertEqual(self.codes(r), {'TOC_BACKTRACK'})
        self.assertEqual(r['summary']['reachable'], 22)
        self.assertEqual(r['renditions'][0]['spine'][0]['linear'], 'no')

    def test_invalid_and_unchecked(self):
        for value, code in [
            ('../../oops', 'OUTSIDE_ROOT'), ('x%2Fy', 'INVALID_PATH'), ('bad%ZZ', 'INVALID_URL'),
            ('s04.xhtml#epubcfi(/2)', 'SPECIAL_FRAGMENT'), ('https://example.org', 'EXTERNAL_TOC'),
            ('s04.xhtml?q=1', 'QUERY')]:
            with self.subTest(value=value):
                r = self.copy({NAV: [(b's04.xhtml#pgepubid00492', value.encode())]})
                self.assertIn(code, self.codes(r))
                self.assertEqual(r['summary']['reachable'], 21)

    def test_base_fragment_only_and_wrong_namespace(self):
        r = self.copy({NAV: [(b'<head>', b'<head><base href="s04.xhtml"/>'),
                              (b's04.xhtml#', b'#')]})
        self.assertEqual(r['summary']['reachable'], 22)
        r = self.copy({DOC: [(b'http://www.w3.org/1999/xhtml', b'urn:fake')]})
        self.assertIn('CONTENT_ROOT', self.codes(r))

    def test_heading_links_are_outside_contents_list(self):
        r = self.copy({NAV: [(b'<h2>THE CONTENTS</h2>', b'<h2><a href="missing.xhtml">INDEX</a></h2>')]})
        self.assertEqual(r['summary']['toc'], 22)
        self.assertEqual(r['summary']['errors'], 0)

    def test_inline_image_names_and_text_tails(self):
        for inner, expected in [
            ('<img src="x" alt="Catalogue"/>', 'Catalogue'),
            ('<em>First</em> <img alt="picture" src="x"/> and <b>last</b>', 'First picture and last'),
            ('<img src="x" title="Preview"/>', 'Preview'),
        ]:
            with self.subTest(inner=inner):
                r = self.copy({NAV: [(b'>BIBLIOGRAPHY</a>', ('>'+inner+'</a>').encode())]})
                self.assertEqual(r['renditions'][0]['toc'][1]['label'], expected)

    def test_orphan_links_do_not_form_a_toc(self):
        r = self.copy({NAV: [(b'<ol id="tocList">', b'<ol xmlns="urn:other" id="tocList">')]})
        self.assertIn('TOC_STRUCTURE', self.codes(r))

    def test_editor_coordinates_disambiguate_equal_labels(self):
        report = self.copy({NAV: [(b'>BIBLIOGRAPHY</a>', b'>Chapter</a>'),
                                  (b'>INTRODUCTORY</a>', b'>Chapter</a>')]})
        first, second = report['renditions'][0]['toc'][1:3]
        self.assertEqual(first['breadcrumb'], second['breadcrumb'])
        self.assertEqual(first['list_path'], [1, 1])
        self.assertEqual(second['list_path'], [1, 2])
        self.assertNotEqual(first['source_id'], second['source_id'])
        self.assertIn('toc > ol/li[1] > ol/li[2] > a', entry_report(report, 3))

    def test_heading_group_and_cli_location(self):
        report = audit(SAMPLE)
        entry = report['renditions'][0]['toc'][4]
        self.assertEqual(entry['list_path'], [1, 3, 1, 1])
        self.assertEqual(entry['breadcrumb'][-3:],
                         ['Abram S. Isaacs', '190 A FOUR-LEAVED CLOVER', 'I. The Rabbi and the Diadem'])
        p = subprocess.run([sys.executable, ROOT/'spine_walk.py', SAMPLE, '--entry', '5'],
                           capture_output=True, text=True, check=True)
        self.assertIn('EPUB/s04.xhtml#pgepubid99001', p.stdout)
        edit(SAMPLE, self.path)
        broken = audit(self.path)
        self.assertIn('MISSING_ID', entry_report(broken, 2))
        self.assertNotIn('MISSING_ID', entry_report(broken, 3))
        self.assertEqual(broken['renditions'][0]['issues'][0]['toc_index'], 2)

    def test_malformed_input(self):
        self.path.write_bytes(b'not a zip')
        self.assertEqual(self.codes(audit(self.path)), {'INPUT'})
        r = self.copy({DOC: [(b'<head>', b'<head><')]})
        self.assertIn('UNREADABLE_XML', self.codes(r))
        self.assertEqual(r['summary']['reachable'], 0)


if __name__ == "__main__":
    unittest.main()
