import datetime
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import onix_audit as audit


def report(country='US', day='2016-01-02', **kwargs):
    return audit.evaluate((ROOT / 'examples/winter-offers.xml').read_bytes(),
                          country, datetime.date.fromisoformat(day), **kwargs)


class QuoteRules(unittest.TestCase):
    def test_google_example_day_before_first_last_after(self):
        cases = [('2015-12-20', 'excluded'), ('2015-12-21', 'included'),
                 ('2016-01-02', 'included'), ('2016-01-03', 'excluded')]
        for day, expected in cases:
            with self.subTest(day=day):
                self.assertEqual(report(day=day)['offers'][1]['state'], expected)

    def test_world_minus_ca_and_unknown_region(self):
        self.assertEqual(report('CA')['offers'][0]['state'], 'excluded')
        self.assertEqual(report()['offers'][-1]['state'], 'review')

    def test_only_comparable_conflict_with_two_source_paths(self):
        result = report()
        self.assertEqual(len(result['conflicts']), 1)
        conflict = result['conflicts'][0]
        self.assertEqual(conflict['amounts'], ['9.99', '10.99'])
        self.assertEqual(len(set(conflict['paths'])), 2)
        self.assertTrue(all('Price[' in path for path in conflict['paths']))

    def test_supplier_and_currency_filters(self):
        result = report(supplier='Other Supply', currency='CAD')
        self.assertEqual([r['amount'] for r in result['offers'] if r['state']=='included'], ['13.50'])

    def test_short_form_range_and_header_defaults(self):
        data = (ROOT/'examples/short-range.xml').read_bytes()
        results = [audit.evaluate(data,'DE',datetime.date.fromisoformat(day))['offers'][0]
                   for day in ['2017-12-31','2018-01-01','2018-12-31','2019-01-01']]
        self.assertEqual([r['state'] for r in results], ['excluded','included','included','excluded'])
        self.assertEqual((results[1]['currency'],results[1]['price_type']), ('EUR','04'))

    def test_unknown_inherited_market(self):
        data = (ROOT/'examples/short-range.xml').read_text()
        data = data.replace('<publishingdetail>','<omitted>').replace('</publishingdetail>','</omitted>')
        self.assertEqual(audit.evaluate(data.encode(),'DE',datetime.date(2018,5,5))['offers'][0]['state'],'review')

    def test_public_guide_four_day_oracle(self):
        data = (ROOT/'examples/retailer-guide.xml').read_bytes()
        for day,amount in [('2015-12-20','9.99'),('2015-12-21','4.99'),
                           ('2016-01-02','4.99'),('2016-01-03','9.99')]:
            r = audit.evaluate(data,'US',datetime.date.fromisoformat(day))
            self.assertEqual([o['amount'] for o in r['offers'] if o['state']=='included'],[amount])
            self.assertEqual(r['conflicts'],[])

    def test_short_supplier_id(self):
        data = (ROOT/'examples/short-range.xml').read_text()
        data = data.replace('<j137>Example distributor</j137>',
            '<supplieridentifier><j345>01</j345><b233>desk</b233><b244>A-77</b244></supplieridentifier>')
        row = audit.evaluate(data.encode(),'DE',datetime.date(2018,2,1),supplier='A-77')['offers'][0]
        self.assertEqual(row['state'],'included')
        self.assertEqual(row['supplier_ids'],[('01','desk','A-77')])

    def test_unpriced_notice(self):
        data = (ROOT/'examples/short-range.xml').read_text()
        start, end = data.index('<price>'), data.index('</price>') + len('</price>')
        data = (data[:start] + '<j192>04</j192>' + data[end:]).encode()
        r = audit.evaluate(data,'DE',datetime.date(2018,2,1))
        self.assertEqual(r['offers'],[])
        self.assertEqual(r['notices'][0]['unpriced_type'],'04')

    def test_unknown_condition_and_reversed_window(self):
        data = (ROOT/'examples/short-range.xml').read_text()
        for variant in [data.replace('<price>', '<price><j263>50</j263>'),
                        data.replace('2018010120181231','2018123120180101')]:
            row = audit.evaluate(variant.encode(),'DE',datetime.date(2018,5,1))['offers'][0]
            self.assertEqual(row['state'],'review')

    def test_refuse_wrong_release_and_dtd(self):
        for data in [b'<ONIXMessage release="2.1"/>',
                     b'<!DOCTYPE ONIXMessage><ONIXMessage release="3.0"/>']:
            with self.assertRaises(ValueError):
                audit.evaluate(data,'US',datetime.date(2016,1,2))

    def test_cli_error_and_success(self):
        args=[sys.executable, str(ROOT/'onix_audit.py'),str(ROOT/'examples/winter-offers.xml'),'--country','US','--date']
        result=subprocess.run(args+['2016-02-30'],capture_output=True)
        self.assertEqual(result.returncode,2)
        self.assertEqual(result.stdout,b'')
        result=subprocess.run(args+['2016-01-02','--format','json'],capture_output=True)
        self.assertEqual(result.returncode,0)
        self.assertEqual(len(json.loads(result.stdout)['conflicts']),1)


if __name__ == '__main__':
    unittest.main()
