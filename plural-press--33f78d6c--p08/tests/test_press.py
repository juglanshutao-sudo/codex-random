import json
from pathlib import Path
import subprocess
import sys
import unittest

from plural_press import lint
from po_reader import POError
from signatures import signature, FormatError


ROOT = Path(__file__).resolve().parents[1]
HEADER = 'msgid ""\nmsgstr ""\n"Plural-Forms: nplurals=2; plural=(n == 1);\\n"\n'


class Signatures(unittest.TestCase):
    def test_equivalents(self):
        for src, target in [('%s %*.*f', '%4$*2$.*3$G %1$s'), ('%u %% %d', '%1$x %2$i %%'),
                            ('%lu %hhd %ls %Lf', '%4$Le %3$ls %2$hhi %1$lo'),
                            ('%d', '%1$i twice %1$d')]:
            with self.subTest(src=src, target=target):
                self.assertEqual({i:a.kind for i,a in signature(src).items()},
                                 {i:a.kind for i,a in signature(target).items()})

    def test_bad_directives(self):
        for fmt in ['%', '%q', '%2$d', '%5000$d', '%0$d', '%1$d %1$s', '%2$.*f', '%1$*2$d %s',
                    '%Ld', '%hhf', '%05n', '%<PRIu64>', '%m', '%I64d! %*2$d']:
            with self.subTest(fmt=fmt), self.assertRaises(FormatError):
                signature(fmt)


class Catalogs(unittest.TestCase):
    def test_real_catalog(self):
        stats, issues = lint((ROOT / 'examples/git-de.po').read_text())
        self.assertEqual((stats['checked'], stats['translations'], issues), (4, 6, []))

    def test_fuzzy_obsolete_lines_references_context(self):
        text = (ROOT / 'examples/review.po').read_text()
        stats, issues = lint(text)
        self.assertEqual([d['code'] for d in issues], ['type', 'missing'])
        self.assertEqual((issues[0]['line'], issues[0]['source_line']), (13, 10))
        self.assertEqual((issues[0]['references'], issues[0]['context']), (['ui/receipt.c:91'], 'receipt'))
        self.assertEqual((issues[1]['field'], issues[1]['source_line']), ('msgstr[1]', 17))
        self.assertEqual((stats['fuzzy'],stats['unflagged'],stats['obsolete']), (1,1,1))
        self.assertEqual(len(lint(text, True)[1]), 3)

    def test_adjacent_entries_flags_literal_empty_and_previous(self):
        text = ('#, c-format\n#| msgid "old %p"\nmsgid "%s"\nmsgstr ""\n'
                'msgid "80%"\nmsgstr "70%"\n#, possible-c-format\nmsgid "%ld"\nmsgstr "%s"\n'
                '#, c-format, no-c-format\nmsgid "80%"\nmsgstr "%"\n')
        stats, issues = lint(text)
        self.assertEqual((stats['checked'], stats['empty'], stats['unflagged'], issues), (1,1,3,[]))

    def test_plural_one_can_be_second(self):
        text = HEADER + '#, c-format\nmsgid "One page"\nmsgid_plural "%d pages"\nmsgstr[0] "%d Seiten"\nmsgstr[1] "Eine Seite"\n'
        self.assertEqual(lint(text)[1], [])
        self.assertEqual(lint(text.replace('[0] "%d Seiten"','[0] "Seiten"'))[1][0]['code'], 'missing')

    def test_bad_po(self):
        for text in ['msgid "x"', 'msgid "x"\nmsgstr[0] "y"', '"stray"', 'msgid "bad\\q"',
                     'msgid "a" tail', 'wrong "abc"', 'msgid "a"\nmsgstr "b"\nmsgstr "c"',
                     'msgid "a"\nmsgid_plural "b"\nmsgstr[1] "oops"',
                     HEADER.replace('(n == 1)', '(bad + 4)'), HEADER.replace('(n == 1)', '8')]:
            with self.subTest(text=text), self.assertRaises(POError):
                lint(text)

    def test_plural_cardinality(self):
        text = HEADER + '#, c-format\nmsgid "%d cat"\nmsgid_plural "%d cats"\nmsgstr[0] "%d chats"\n'
        self.assertEqual([p['code'] for p in lint(text)[1]], ['forms'])

    def test_boundaries_across_fragments(self):
        text = '#, c-format\nmsgid "%"\n"d"\nmsgstr ""\n"line\\n"\n"%"\n"p"\n'
        issues = lint(text)[1]
        self.assertEqual((issues[0]['line'], issues[0]['source_line']), (6,2))

    def test_cli_input_error_and_recovery(self):
        result = subprocess.run([sys.executable, '-B', ROOT/'plural_press.py', '--json', '-',
                                 ROOT/'examples/review.po'], input=b'\xff', capture_output=True)
        self.assertEqual(result.returncode, 2)
        out = json.loads(result.stdout)
        self.assertEqual(out['files'][0]['diagnostics'][0]['code'], 'input')
        self.assertEqual(len(out['files'][1]['diagnostics']), 2)

    def test_bom_and_crlf(self):
        text = b'\xef\xbb\xbf#, c-format\r\nmsgid "%s"\r\nmsgstr "%1$s"\r\n'
        result = subprocess.run([sys.executable, '-B', ROOT/'plural_press.py', '--json', '-'],
                                input=text, capture_output=True)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)['files'][0]['stats']['translations'], 1)


if __name__ == '__main__':
    unittest.main()
