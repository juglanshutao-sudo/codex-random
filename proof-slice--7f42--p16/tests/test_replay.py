import io
import unittest
from pathlib import Path

from proofslice import render
from vipr import Certificate, Problem

ROOT = Path(__file__).resolve().parents[1]
BRANCH = (ROOT/'examples/two-shifts.vipr').read_text()
WINDOW = (ROOT/'examples/empty-window.vipr').read_text()
SLICED = (ROOT/'evidence/combined.vipr').read_text()


class ExactReplay(unittest.TestCase):
    def both_refuse(self, source, status, phrase):
        for release in (False,True):
            with self.subTest(release=release),self.assertRaises(Problem) as ctx:
                Certificate(io.StringIO(source),release=release)
            report = ctx.exception.report
            self.assertEqual(report['status'],status)
            self.assertIn(phrase,report['message'])
        return report

    def test_branch_requires_discharge(self):
        cert=Certificate(io.StringIO(BRANCH))
        self.assertEqual(cert.assumptions(cert.labels['leftcost']),{cert.labels['left']})
        with self.assertRaisesRegex(Problem,'open branch'):
            render(cert,cert.labels['leftcost'])
        text,stats=render(cert,cert.labels['combined'])
        self.assertEqual(stats['slice_derivations'],5)
        self.assertEqual(Certificate(io.StringIO(text),release=True).rows[-1].sense,'G')

    def test_misdeclared_expiry_is_caught_after_release(self):
        src=SLICED.replace('left L 0 1 0 1 { asm } 7','left L 0 1 0 1 { asm } 5')
        self.assertNotEqual(src,SLICED)
        report=self.both_refuse(src,'invalid','retired')
        self.assertIn('retired_at',report['premises'][1])

    def test_global_check_includes_tail(self):
        bad=BRANCH.replace('published G 1 OBJ','published G 2 OBJ')
        report=self.both_refuse(bad,'invalid','computed row')
        self.assertEqual(report['name'],'published')
        self.assertEqual(report['premises'][0]['weight'],'1')

    def test_invalid_rounding_continuous(self):
        self.both_refuse(WINDOW.replace('INT 1\n0','INT 0'),'invalid','rounding')

    def test_open_final_assumption(self):
        bad=BRANCH.replace('lin 1 9 1','lin 1 6 1')
        self.both_refuse(bad,'invalid','undischarged')

    def test_bad_solution(self):
        self.both_refuse(BRANCH.replace('witness 1 1 1','witness 1 1 0'),'invalid','violates model')

    def test_unknown_and_incomplete(self):
        self.both_refuse(WINDOW.replace('lin 1 1 1','sol'),'unsupported',"'sol'")
        self.both_refuse(WINDOW.replace('lin 1 1 1','lin incomplete 1'),'incomplete','completion')

    def test_target_replaces_original_objective(self):
        cert=Certificate(io.StringIO(WINDOW))
        text,stats=render(cert,cert.labels['wholehigh'])
        self.assertEqual(stats['direction'],'max')
        self.assertEqual(Certificate(io.StringIO(text)).hi,0)

    def test_output_canonicalizes_decimal(self):
        cert=Certificate(io.StringIO(WINDOW.replace('1/3','0.25')))
        text,_=render(cert,cert.labels['wholelow'])
        self.assertIn('1/4',text)

    def test_inconsistent_senses(self):
        self.both_refuse(WINDOW.replace('3 1 4 -1','3 1 4 1'),'invalid','opposite')

    def test_data_after_derivation_count(self):
        self.both_refuse(WINDOW+'tail\n','invalid','trailing')

    def test_large_forward_reference(self):
        self.both_refuse(BRANCH.replace('lin 1 9 1','lin 1 20 1'),'invalid','outside')

    def test_percent_in_identifiers_survives_export(self):
        source = BRANCH.replace('shift cost\n', 'shift hazard%rate\n').replace('combined G', 'basis%a G')
        cert = Certificate(io.StringIO(source))
        self.assertEqual(cert.names, ['shift', 'hazard%rate'])
        text, result = render(cert, cert.labels['basis%a'])
        self.assertEqual(result['target'], 'basis%a')
        self.assertIn(b'shift hazard%rate\n', text.encode())
        self.assertIn(b'\nbasis%a G ', text.encode())
        self.assertEqual(Certificate(io.StringIO(text)).names, cert.names)

    def test_mid_header_comment_refused(self):
        self.both_refuse(BRANCH.replace('INT 1\n','% arbitrary\nINT 1\n'),'invalid','expected INT')

    def test_annotated_derivations_and_row_comments(self):
        source = ('% header note\n' + BRANCH
                  .replace('early G', '% note about the next model row\nearly G')
                  .replace('left L', '% note about the next step\nleft L')
                  .replace('{ asm } -1\n', '{ asm } -1 % vipr id\n'))
        self.assertEqual(Certificate(io.StringIO(source)).count, 8)
