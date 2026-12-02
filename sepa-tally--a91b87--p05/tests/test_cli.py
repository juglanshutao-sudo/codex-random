"""Black-box acceptance tests using synthetic local XML."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
BALANCED = (ROOT / 'examples/balanced.xml').read_text()
SAMPLE = ROOT / 'examples'


def run(xml, *opts):
    raw = xml.encode() if isinstance(xml, str) else xml
    return subprocess.run([sys.executable, '-B', str(ROOT / 'tally.py'), '-', *opts],
                          input=raw, capture_output=True)


def report(xml, code):
    result = run(xml, '--json')
    assert result.returncode == code, result.stderr.decode() or result.stdout.decode()
    return json.loads(result.stdout)


class CliTests(unittest.TestCase):
    def test_reconciled_group_and_each_batch(self):
        data = report(BALANCED, 0)
        self.assertEqual(data['group']['measured_eur'], '33.81')
        self.assertEqual([r['measured_eur'] for r in data['batches']], ['10.30', '23.51'])
        self.assertEqual(data['group']['observed_count'], 5)
        self.assertEqual(data['batches'][1]['transfers'][0]['amount_eur'], '20.15')

    def test_offset_errors_survive_balancing_group(self):
        data = report((SAMPLE / 'offset.xml').read_bytes(), 1)
        self.assertEqual(data['group']['sum_delta_eur'], '0.00')
        self.assertEqual([r['sum_delta_eur'] for r in data['batches']], ['0.02', '-0.02'])
        self.assertEqual([r['path'] for r in data['findings']],
                         ['PmtInf[1]/CtrlSum', 'PmtInf[2]/CtrlSum'])

    def test_one_bad_amount_suppresses_its_parent_totals_only(self):
        data = report(BALANCED.replace('>0.10<', '>0.105<'), 1)
        self.assertIsNone(data['group']['measured_eur'])
        self.assertIsNone(data['batches'][0]['measured_eur'])
        self.assertEqual(data['batches'][1]['measured_eur'], '23.51')
        self.assertEqual(data['findings'][0]['path'], 'PmtInf[1]/CdtTrfTxInf[1]/Amt/InstdAmt')

    def test_all_transaction_amount_errors_are_visible(self):
        for replacement in ['<EqvtAmt/>','<InstdAmt>0.10</InstdAmt>',
                            '<InstdAmt Ccy="USD">0.10</InstdAmt>',
                            '<InstdAmt Ccy="EUR">0</InstdAmt>',
                            '<InstdAmt Ccy="EUR">1000000000</InstdAmt>',
                            '<InstdAmt Ccy="EUR">1e1</InstdAmt>',
                            '<InstdAmt Ccy="EUR">0.10</InstdAmt><EqvtAmt/>',
                            '<InstdAmt Ccy="EUR">1<x/>0</InstdAmt>']:
            with self.subTest(replacement=replacement):
                data = report(BALANCED.replace('<InstdAmt Ccy="EUR">0.10</InstdAmt>', replacement), 1)
                self.assertIsNone(data['group']['measured_eur'])

    def test_partial_totals_never_masquerade_as_a_reconciled_total(self):
        sample = (SAMPLE / 'unmeasurable.xml').read_bytes()
        data = report(sample, 1)
        group = data['group']
        self.assertEqual((group['measurable_count'], group['known_eur']), (3, '30.35'))
        self.assertIsNone(group['measured_eur'])
        self.assertIsNone(group['sum_delta_eur'])
        self.assertEqual([(r['measurable_count'], r['known_eur']) for r in data['batches']],
                         [(2, '10.20'), (1, '20.15')])
        self.assertIn(b'3/5 measurable; known EUR 30.35', run(sample).stdout)

    def test_control_errors_are_independent(self):
        damaged = BALANCED.replace('<NbOfTxs>5</NbOfTxs>', '<NbOfTxs>6</NbOfTxs>')
        damaged = damaged.replace('<CtrlSum>10.30</CtrlSum>', '')
        data = report(damaged, 1)
        self.assertEqual(data['group']['count_delta'], 1)
        self.assertEqual({row['path'] for row in data['findings']}, {'GrpHdr/NbOfTxs', 'PmtInf[1]/CtrlSum'})

    def test_duplicate_and_ill_formed_controls(self):
        for field in ['<CtrlSum>33.81</CtrlSum><CtrlSum>33.81</CtrlSum>',
                      '<CtrlSum>33.810</CtrlSum>', '<CtrlSum>1234567890123456789</CtrlSum>']:
            self.assertEqual(report(BALANCED.replace('<CtrlSum>33.81</CtrlSum>', field), 1)
                             ['findings'][0]['path'], 'GrpHdr/CtrlSum')
        data = report(BALANCED.replace('>5</NbOfTxs>', '>1.5</NbOfTxs>'), 1)
        self.assertIsNone(data['group']['declared_count'])

    def test_limits_and_equivalent_decimal_forms(self):
        data = report(BALANCED.replace('>0.10<','>+.1<').replace('>10<','>00010.<'), 0)
        self.assertEqual(data['group']['measured_eur'], '33.81')
        data = report(BALANCED.replace('>0.10<','>999999999.99<'), 1)
        self.assertEqual(data['group']['measured_eur'], '1000000033.70')

    def test_only_xml_whitespace_is_collapsed_in_amounts(self):
        data = report(BALANCED.replace('>0.10<', '> 0.10 <'), 1)
        self.assertIsNone(data['batches'][0]['transfers'][0]['amount_eur'])
        valid = report(BALANCED.replace('>0.10<', '>&#x9;0.10&#xA;<'), 0)
        self.assertEqual(valid['group']['measured_eur'], '33.81')

    def test_namespace_prefix_does_not_change_results(self):
        from xml.etree import ElementTree
        prefixed = ElementTree.tostring(ElementTree.fromstring(BALANCED))
        self.assertEqual(report(prefixed, 0)['group']['measured_eur'], '33.81')

    def test_document_errors_are_machine_readable(self):
        for xml in ['<', BALANCED.replace('001.001.09','001.001.03'),
                    BALANCED.replace('<GrpHdr>', '<GrpHdr/><GrpHdr>'),
                    BALANCED.replace('<PmtInf>', '<PmtInf xmlns="urn:other">', 1),
                    BALANCED.replace('<CdtTrfTxInf>', '<CdtTrfTxInf xmlns="urn:other">', 1),
                    BALANCED.replace('<Document ', '<!DOCTYPE Document><Document '),
                    '<Document xmlns="urn:iso:std:iso:20022:tech:xsd:pain.001.001.09"/>']:
            with self.subTest(xml=xml[:60]):
                self.assertEqual(report(xml, 2)['status'], 'input_error')

    def test_no_sensitive_identifiers_in_report(self):
        source = BALANCED.replace('DEMO-A', 'private-account-123').replace('SYNTHETIC-CYCLE', 'secret-message-id')
        for kind in [[], ['--json']]:
            output = run(source, *kind).stdout
            self.assertNotIn(b'private-account', output)
            self.assertNotIn(b'secret-message', output)

    def test_file_mode_generates_actionable_human_readable_output(self):
        result = subprocess.run([sys.executable, '-B', str(ROOT / 'tally.py'), str(SAMPLE / 'offset.xml')],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn('PmtInf[2]/CtrlSum', result.stdout)
        self.assertIn('-0.02', result.stdout)
