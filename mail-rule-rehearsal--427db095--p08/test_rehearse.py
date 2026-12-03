import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from mailroute import read_headers, run, MAX_HEADER
from rehearse import compare
from sieve_rules import InputError, Parser

BASE = Path(__file__).resolve().parent
EX = BASE / 'examples'
REQ = 'require "fileinto";\n'


def replay(script, data=b'\r\n'):
    return run(Parser(script, 'input').parse(), read_headers(io.BytesIO(data), 'mail'))


class Routes(unittest.TestCase):
    def test_fixture_oracle(self):
        result = compare(EX/'before.sieve', EX/'after.sieve', EX/'mail')
        self.assertEqual(result['changed'], ['01-folded.eml', '02-repeated.eml'])
        self.assertEqual([x['new']['folders'] for x in result['messages']],
                         [[k] for k in ['Print', 'Print', 'Weekly', 'Print', 'INBOX', 'INBOX', 'Receipts']])
        second = result['messages'][1]['new']['branches'][0]
        self.assertEqual(second['witness'], {'header': 'X-Team', 'occurrence': 2, 'key': 'print'})
        self.assertEqual(result['messages'][4]['old']['stop_line'], 9)
        self.assertEqual(result['messages'][5]['new']['actions'][0]['kind'], 'implicit keep')

    def test_stop_propagates_to_outer_script(self):
        script = REQ + 'if header "x" "y" {\nif header "x" "Y" {stop;}\nfileinto "Inner";}\nfileinto "Outer";'
        r = replay(script, b'X: y\r\n')
        self.assertEqual(r['folders'], ['INBOX'])
        self.assertEqual(r['stop_line'], 3)

    def test_multiple_actions_and_same_folder(self):
        r = replay(REQ + 'keep; fileinto "inBox"; fileinto "Work"; stop; fileinto "Later";')
        self.assertEqual(r['folders'], ['INBOX', 'Work'])
        self.assertEqual([a['kind'] for a in r['actions']], ['keep', 'fileinto', 'fileinto'])

    def test_folder_case_sensitive_elsewhere(self):
        self.assertEqual(replay(REQ + 'fileinto "Work"; fileinto "work";')['folders'], ['Work', 'work'])

    def test_ascii_only_and_mime(self):
        data = b'Subject: =?utf-8?Q?=C3=84BC?=\r\n'
        for key, cmp, expected in [('Äbc', 'i;ascii-casemap', True), ('äbc', 'i;ascii-casemap', False),
                                   ('Äbc', 'i;octet', False), ('ÄBC', 'i;octet', True)]:
            with self.subTest(key=key, cmp=cmp):
                r = replay(f'if header :comparator "{cmp}" "subject" "{key}" {{keep;}}', data)
                self.assertEqual(r['branches'][0]['taken'], expected)

    def test_encoded_and_plain_edges_share_routes(self):
        corpus = EX / 'encoding'
        report = compare(corpus/'before.sieve', corpus/'after.sieve', corpus/'mail')
        self.assertEqual(report['changed'], ['encoded.eml', 'plain.eml'])
        for row in report['messages']:
            self.assertEqual(row['new']['actions'], [{'kind': 'fileinto', 'line': 2, 'folder': 'Print'}])
            self.assertTrue(row['new']['branches'][0]['taken'])

    def test_encoded_inner_whitespace_is_significant(self):
        raw = b'Subject: =?utf-8?Q?=09_Pri=09nt_=09?=\r\n'
        for key, expected in [('Pri\tnt', True), ('Pri nt', False), ('Print', False)]:
            r = replay(f'if header "Subject" "{key}" {{stop;}}', raw)
            self.assertEqual(r['branches'][0]['taken'], expected)

    def test_fold_keeps_tab_and_strip_outer_wsp(self):
        r = replay('if header :is "X-Text" "first\tsecond" {stop;}', b'X-Text   :  first\r\n\tsecond  \r\n')
        self.assertEqual(r['stop_line'], 1)

    def test_empty_and_missing(self):
        for data, expected in [(b'X:\r\n', True), (b'Y:\r\n', False)]:
            r = replay('if header :contains "X" "" {keep;}', data)
            self.assertEqual(r['branches'][0]['taken'], expected)

    def test_invalid_test_name_is_no_match(self):
        self.assertFalse(replay('if header "From:" "" {keep;}', b'From:\n')['branches'][0]['taken'])

    def test_comments_keywords_escapes_else(self):
        r = replay(REQ + '/* a\nb */ IF header "To" "nowhere" {stop;} ELSE { fileinto "a\\"#b"; } # end')
        self.assertEqual(r['folders'], ['a"#b'])
        self.assertEqual(r['actions'][0]['line'], 3)

    def test_compile_fails_before_running(self):
        cases = [('stop;\nredirect "x";', 'input:2:1'), ('stop;\nrequire "fileinto";', 'input:2:1'),
                 ('fileinto "Work";', 'preceding require'), ('require "FILEINTO";', 'unsupported capability'),
                 ('if header :comparator "xyz" "X" "" {}', 'unsupported comparator'),
                 ('if header :is :contains "X" "" {}', 'duplicate'), ('keep', "expected ';'"),
                 ('if header "X" "Y" {', "expected '}'"), ('"keep";', 'misplaced'),
                 ('/*missing end', 'unterminated'), ('keep;\n#\0', 'input:2:2')]
        for script, expected in cases:
            with self.subTest(script=script):
                with self.assertRaises(InputError) as err:
                    replay(script)
                self.assertIn(expected, str(err.exception))

    def test_header_errors(self):
        for data in (b' continuation\r\n', b'broken field\r\n', b'x:' + b'x' * MAX_HEADER):
            with self.subTest(prefix=data[:15]):
                with self.assertRaises(InputError):
                    replay('keep;', data)

    def test_explain_source_spans_on_open_corpus(self):
        sample = '07-cpython.eml'
        report = compare(EX/'before.sieve', EX/'after.sieve', EX/'mail', sample)
        source_lines = (EX/'mail'/sample).read_bytes().splitlines()
        traces = report['messages'][0]['old']['branches']
        self.assertEqual(report['total'], 1)
        self.assertEqual(traces[1]['test']['inspected'],
                         [{'field': 'X-Team', 'result': 'absent'}, {'field': 'X-Desk', 'result': 'absent'}])
        self.assertEqual(traces[0]['test']['inspected'][0]['result'], 'no match')
        trace = traces[-1]['test']['inspected'][0]
        self.assertEqual(trace['lines'], [3, 4])
        first, last = trace['lines']
        self.assertTrue(source_lines[first - 1].startswith(b'Received:'))
        self.assertIn(traces[-1]['witness']['key'].encode(), source_lines[last - 1])

    def test_explain_repeated_header_and_ignore_untested_fields(self):
        row = compare(EX/'before.sieve', EX/'after.sieve', EX/'mail', '02-repeated.eml')['messages'][0]
        visits = row['new']['branches'][0]['test']['inspected']
        self.assertEqual([(v['occurrence'], v['lines'], v['result']) for v in visits],
                         [(1, [6, 6], 'no match'), (2, [7, 7], 'match')])
        self.assertEqual(row['new']['folders'], ['Print'])

    def test_explain_rejects_unknown_file(self):
        with self.assertRaisesRegex(InputError, 'no .eml entry'):
            compare(EX/'before.sieve', EX/'after.sieve', EX/'mail', '../elsewhere.eml')

    def test_cli_real_files_and_atomic_error(self):
        args = [sys.executable, '-B', str(BASE/'rehearse.py'), str(EX/'before.sieve'), str(EX/'after.sieve')]
        cli = subprocess.run(args + [str(EX/'mail'), '--json'], capture_output=True, text=True)
        self.assertEqual(cli.returncode, 0, cli.stderr)
        self.assertEqual(len(json.loads(cli.stdout)['changed']), 2)
        with tempfile.TemporaryDirectory(prefix='p08-check-') as tmp:
            path = Path(tmp)
            (path/'a.eml').write_bytes(b'X: print\n\n')
            (path/'z.eml').write_bytes(b'broken\n')
            cli = subprocess.run(args + [tmp], capture_output=True, text=True)
            self.assertEqual((cli.returncode, cli.stdout), (2, ''))
            self.assertIn('z.eml:1:', cli.stderr)


if __name__ == '__main__':
    unittest.main()
