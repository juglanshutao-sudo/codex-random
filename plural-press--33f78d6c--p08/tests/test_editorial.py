from pathlib import Path
import unittest

from plural_press import lint


HERE = Path(__file__).resolve().parents[1]
EXAMPLE = (HERE / 'examples/singular-content.po').read_text()


class EditorialPolicy(unittest.TestCase):
    def test_compatibility_and_editorial_gates(self):
        self.assertEqual(lint(EXAMPLE)[1], [])
        findings = lint(EXAMPLE, keep_singular_arguments=True)[1]
        self.assertEqual(len(findings), 1)
        issue = findings[0]
        self.assertEqual((issue['code'], issue['line'], issue['source_line'], issue['context'],
                          issue['argument'], issue['source_field']),
                         ('singular-missing', 11, 9, 'operator-panel', 1, 'msgid'))
        repaired = EXAMPLE.replace('"Ein Auftrag"', '"Ein Auftrag für %s"')
        self.assertEqual(lint(repaired, keep_singular_arguments=True)[1], [])

    def test_one_is_at_index_one(self):
        value = EXAMPLE.split('#: queue/export')[0].replace('n != 1', 'n == 1')
        value = value.replace('[0] "Ein Auftrag"', '[0] "%1$s: %2$d"').replace('[1] "%1$s hat %2$d Aufträge"', '[1] "Ein Auftrag"')
        findings = lint(value, keep_singular_arguments=True)[1]
        self.assertEqual([(f['code'], f['field']) for f in findings], [('singular-missing', 'msgstr[1]')])

    def test_used_types_still_must_match(self):
        value = EXAMPLE.replace('"Ein Auftrag"', '"Ein Auftrag für %d"')
        for editorial in [False, True]:
            findings = lint(value, keep_singular_arguments=editorial)[1]
            self.assertEqual([(f['code'], f['field']) for f in findings], [('type', 'msgstr[0]')])

    def test_disagreeing_original_sources(self):
        value = EXAMPLE.split('#: queue/export')[0].replace('One job for %s', 'One job for %u')
        self.assertEqual(lint(value)[1], [])
        issue, = lint(value, keep_singular_arguments=True)[1]
        self.assertEqual((issue['code'], issue['field'], issue['line'], issue['source_line']),
                         ('source-contract', 'msgid', 9, 10))

    def test_multi_count_form_remains_strict(self):
        value = EXAMPLE.split('#: queue/export')[0].replace('n != 1', 'n > 1')
        for editorial in [False, True]:
            issues = lint(value, keep_singular_arguments=editorial)[1]
            self.assertEqual([d['code'] for d in issues], ['missing', 'missing'])

    def test_macro_multiline_offset(self):
        text = '#, c-format\nmsgid "%s %*<PRIu32>"\nmsgstr ""\n"%1$s "\n"%3$*2$<PRIu64>"\n'
        issue, = lint(text)[1]
        self.assertEqual((issue['code'], issue['line'], issue['source_line'], issue['argument']), ('type', 5, 2, 3))
