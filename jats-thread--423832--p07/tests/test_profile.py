"""Differences between general JATS and PMC's xref recommendations."""
import io
import unittest

from jats_thread import audit


def report(xml, profile):
    return audit(io.BytesIO(xml.encode()), 'profile.xml', True, profile)


class DeliveryProfile(unittest.TestCase):
    def test_multi_target_policy_depends_on_destination(self):
        source = '<article><fig id="a"/><fig id="b"/><xref ref-type="fig" rid="a b">Figures 1–2</xref></article>'
        for profile in ('general', 'pmc-xref'):
            with self.subTest(profile=profile):
                result = report(source, profile)
                self.assertEqual(result['summary']['edge_status'], {'matched': 2})
                self.assertEqual([i['code'] for i in result['findings']],
                                 ['pmc-multiple-rid'] if profile == 'pmc-xref' else [])
                self.assertEqual(result['profile'], profile)

    def test_rendered_markup_and_missing_callout_content(self):
        source = ('<article><ref id="r"/><xref ref-type="bibr" rid="r"><sup>1</sup></xref>'
                  '<xref rid="r" id="call"> \t</xref></article>')
        issues = report(source, 'pmc-xref')['findings']
        self.assertCountEqual([i['code'] for i in issues], ['pmc-empty-text', 'pmc-missing-type', 'pmc-xref-id'])
        self.assertEqual(report(source, 'general')['summary']['errors'], 0)

    def test_profile_does_not_hide_broken_edges(self):
        source = '<article><xref ref-type="fig" rid="missing also-missing">Figs 1–2</xref></article>'
        result = report(source, 'pmc-xref')
        self.assertEqual(result['summary']['errors'], 3)
        self.assertEqual(result['summary']['edge_status'], {'missing-target': 2})
