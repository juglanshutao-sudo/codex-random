import io
import json
from pathlib import Path
import subprocess
import sys
import unittest

from jats_thread import InputError, audit

ROOT = Path(__file__).resolve().parents[1]


def run(xml, links=True):
    return audit(io.BytesIO(xml.encode()), 'fixture.xml', links)


class Integrity(unittest.TestCase):
    def test_ordered_edges_and_independent_diagnostics(self):
        with (ROOT/'examples/galley.xml').open('rb') as stream:
            r = audit(stream, 'galley', True)
        self.assertEqual([e['status'] for e in r['links']], [
            'matched','matched','wrong-type','matched','missing-target','ambiguous-target'])
        self.assertEqual(r['summary']['errors'], 5)
        duplicate = next(i for i in r['findings'] if i['code'] == 'duplicate-id')
        self.assertEqual(duplicate['location']['line'], 11)
        self.assertEqual(duplicate['related'][0]['line'], 12)

    def test_namespaced_article_and_foreign_name_collisions(self):
        r = run("""<article xmlns="urn:publisher" xmlns:m="urn:math"><body>
          <m:xref rid="bogus"/><xref ref-type="fig" rid="f g"/>
          <m:fig id="f"/><fig xml:id="g"/></body></article>""")
        self.assertEqual(r['summary']['xrefs'], 1)
        self.assertEqual([e['status'] for e in r['links']], ['wrong-type', 'matched'])
        self.assertEqual(r['namespaces'], {'n1':'urn:publisher', 'n2':'urn:math'})
        self.assertEqual(r['links'][0]['source']['path'], '/n1:article[1]/n1:body[1]/n1:xref[1]')

    def test_xml_whitespace_and_order(self):
        r = run('<article><xref rid="a&#9;b&#10;a a&#160;b"/><fig id="a"/><fig id="b"/></article>')
        self.assertEqual([e['rid'] for e in r['links']], ['a', 'b', 'a', 'a\xa0b'])
        self.assertEqual([i['code'] for i in r['findings']], ['repeated-rid', 'missing-target'])

    def test_normalized_id_targets_and_collisions(self):
        r = run('<article><fig xml:id="  a  "/><xref ref-type="fig" rid="a"/></article>')
        self.assertEqual(r['summary']['edge_status'], {'matched': 1})
        r = run('<article><fig xml:id=" a "/><fig id="  a "/><xref rid="a"/></article>')
        self.assertEqual([i['code'] for i in r['findings']], ['duplicate-id', 'ambiguous-target'])
        r = run('<article><fig id=" a " xml:id="a"/><xref rid="a"/></article>')
        self.assertEqual(r['summary']['errors'], 0)

    def test_malformed_identifiers_do_not_hide_unresolved_edges(self):
        r = run('<article><fig id=""/><fig id="a b"/><fig xml:id="a:b"/><fig id="2"/><fig id="名"/><xref rid="名 2"/></article>')
        self.assertEqual(r['summary']['errors'], 5)
        self.assertEqual(r['summary']['distinct_ids'], 1)
        self.assertEqual(r['summary']['edge_status'], {'resolved-untyped': 1, 'missing-target': 1})

    def test_external_doctype_and_published_jats(self):
        with (ROOT/'examples/elife-00799-v2.xml').open('rb') as stream:
            r = audit(stream, 'published')
        self.assertEqual(r['summary']['edge_status'], {'matched':4})

    def test_variants_and_unspecified_type(self):
        r = run('''<article><fig-group id="g"/><ref><mixed-citation id="r"/></ref>
            <xref ref-type="fig" rid="g"/><xref ref-type="bibr" rid="r"/><xref rid="g"/>
            <xref ref-type="custom" custom-type="inventory" rid="r"/></article>''')
        self.assertEqual(r['summary']['edge_status'], {'matched':2,'resolved-untyped':2})
        self.assertEqual(r['findings'], [])

    def test_unknown_type_is_visible_without_masking_link_resolution(self):
        r = run('<article><fig id="x"/><xref ref-type="figure" rid="x"/><xref ref-type="plate" rid="x"/></article>')
        self.assertEqual([i['code'] for i in r['findings']], ['unknown-ref-type'])
        self.assertEqual(r['summary']['edge_status'], {'resolved-untyped': 2})

    def test_table_footnote_context(self):
        r = run('<article><fn id="g"/><table-wrap><table-wrap-foot><fn id="f"/></table-wrap-foot></table-wrap><xref ref-type="table-fn" rid="g f"/></article>')
        self.assertEqual([e['status'] for e in r['links']], ['wrong-type','matched'])

    def test_unreadable_xml_discards_partial(self):
        for bad in ('<article><xref rid="x"/></wrong>', '<html/>', '<article>&oops;</article>'):
            with self.subTest(bad=bad), self.assertRaises(InputError):
                run(bad)

    def test_cli_input_and_exit_contract(self):
        for xml, expected in [(b'<article/>', 0), (b'<article><xref/></article>', 1), (b'<article>', 2)]:
            proc = subprocess.run([sys.executable,str(ROOT/'jats_thread.py'),'-','--format','json'],
                                  input=xml, capture_output=True)
            self.assertEqual(proc.returncode, expected)
            if expected == 2:
                self.assertFalse(proc.stdout)
                self.assertIn(b'line', proc.stderr)
            else:
                self.assertEqual(json.loads(proc.stdout)['summary']['errors'], expected)
