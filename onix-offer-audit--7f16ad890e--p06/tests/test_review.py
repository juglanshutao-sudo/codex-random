from datetime import date
from pathlib import Path
import sys
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from onix_audit import evaluate


def snapshot(data):
    return evaluate(data, 'US', date(2016, 1, 2))


def with_ids(sets):
    """Two (or more) SupplyDetails with distinct amounts and caller-provided identifiers."""
    root = ET.Element('ONIXMessage', release='3.0')
    product = ET.SubElement(root, 'Product')
    ET.SubElement(product, 'RecordReference').text = 'same-name'
    ET.SubElement(product, 'NotificationType').text = '04'
    block = ET.SubElement(product, 'ProductSupply')
    market = ET.SubElement(block, 'Market')
    terr = ET.SubElement(market, 'Territory')
    ET.SubElement(terr, 'CountriesIncluded').text = 'US'
    for idx, ids in enumerate(sets):
        detail = ET.SubElement(block, 'SupplyDetail')
        sup = ET.SubElement(detail, 'Supplier')
        ET.SubElement(sup, 'SupplierRole').text = '03'
        for scheme, label, val in ids:
            item = ET.SubElement(sup, 'SupplierIdentifier')
            ET.SubElement(item, 'SupplierIDType').text = scheme
            if label:
                ET.SubElement(item, 'IDTypeName').text = label
            ET.SubElement(item, 'IDValue').text = val
        ET.SubElement(sup, 'SupplierName').text = 'Harbour Books'
        price = ET.SubElement(detail, 'Price')
        for tag, val in [('PriceType','02'),('PriceAmount',str(10+idx)),('CurrencyCode','USD')]:
            ET.SubElement(price, tag).text = val
    return ET.tostring(root)


GLN = ('06', '', '5012345678900')
GLN2 = ('06', '', '4000000000006')
LOCAL = ('01','desk','5012345678900')


class ReviewedInputs(unittest.TestCase):
    def test_deletion_with_and_without_residual_prices(self):
        data = with_ids([[GLN]]).replace(b'<NotificationType>04',b'<NotificationType>05')
        bare = b'<ONIXMessage release="3.1"><Product><RecordReference>Z</RecordReference><NotificationType>05</NotificationType></Product></ONIXMessage>'
        for feed, count in [(data,1),(bare,0)]:
            r = snapshot(feed)
            self.assertEqual((r['offers'],r['conflicts']),([],[]))
            notice, = r['notices']
            self.assertEqual((notice['notification'], notice['ignored_prices']),('05', count))
            self.assertTrue(notice['source'].endswith('NotificationType[1]'))

    def test_common_gln_with_extra_local_identifier(self):
        r = snapshot(with_ids([[GLN],[GLN, LOCAL]]))
        self.assertEqual(len(r['conflicts']),1)
        self.assertEqual(len(r['conflicts'][0]['paths']),2)

    def test_different_gln_same_name_and_different_types_or_namespaces(self):
        for ids in [[[GLN],[GLN2]], [[GLN],[LOCAL]], [[LOCAL],[('01','other',LOCAL[2])]], [[],[]]]:
            self.assertEqual(snapshot(with_ids(ids))['conflicts'],[])

    def test_contradictory_connected_ids(self):
        r = snapshot(with_ids([[GLN,LOCAL],[GLN2, LOCAL]]))
        self.assertEqual([o['state'] for o in r['offers']],['review','review'])
        self.assertEqual(r['conflicts'],[])

    def test_invalid_gln_and_contradiction_inside_one_supplier(self):
        for ids in [[('06','','5012345678901')], [GLN,GLN2]]:
            self.assertEqual(snapshot(with_ids([ids]))['offers'][0]['state'],'review')


class CommercialTerms(unittest.TestCase):
    def setUp(self):
        self.data = with_ids([[GLN], [GLN]])
        self.day = date(2016,1,2)

    def change_first(self, fragment):
        return self.data.replace(b'<PriceAmount>', fragment.encode() + b'<PriceAmount>', 1)

    def test_quantities_and_separate_tiers(self):
        data = self.change_first('<MinimumOrderQuantity>50</MinimumOrderQuantity>')
        for qty,expected in [(None,'review'),(49,'excluded'),(50,'included'),(51,'included')]:
            result = evaluate(data, 'US', self.day, quantity=qty)
            self.assertEqual(result['offers'][0]['state'],expected)
            self.assertEqual(result['conflicts'],[])
            self.assertEqual(result['offers'][0]['minimum_order'],50)

    def test_nested_price_condition_located_value_and_attributes(self):
        data = self.change_first('<PriceCondition><PriceConditionType>01</PriceConditionType></PriceCondition>')
        r = snapshot(data)
        self.assertEqual(r['offers'][0]['state'],'review')
        evidence = next(c for c in r['offers'][0]['checks'] if c['rule']=='unsupported term')
        self.assertTrue(evidence['source'].endswith('PriceCondition[1]'))
        self.assertEqual(evidence['fields'][0]['value'],'01')
        self.assertTrue(evidence['fields'][0]['source'].endswith('PriceConditionType[1]'))

    def test_price_status_and_simple_tax_comparability(self):
        provisional = snapshot(self.change_first('<PriceStatus>01</PriceStatus>'))
        self.assertEqual(provisional['offers'][0]['state'],'review')
        self.assertEqual(provisional['conflicts'],[])
        tax='<Tax><TaxType>01</TaxType><TaxRatePercent>7.00</TaxRatePercent></Tax>'
        explicit = snapshot(self.change_first(tax))
        self.assertEqual(explicit['conflicts'],[])
        self.assertEqual(explicit['offers'][0]['state'],'included')
        both = self.data.replace(b'<PriceAmount>',tax.encode()+b'<PriceAmount>')
        self.assertEqual(len(snapshot(both)['conflicts']),1)
        different = both.replace(b'>7.00<',b'>19<',1)
        self.assertEqual(snapshot(different)['conflicts'],[])

    def test_ambiguous_tax_and_restriction_sources(self):
        mixed = snapshot(self.change_first('<Tax><TaxableAmount>7</TaxableAmount></Tax>'))
        self.assertEqual(mixed['offers'][0]['state'],'review')
        r = snapshot(self.data.replace(b'</Market>',b'<SalesRestriction><SalesRestrictionType>04</SalesRestrictionType></SalesRestriction></Market>'))
        self.assertEqual(r['offers'][0]['state'],'review')
        market = next(c for c in r['offers'][0]['checks'] if c['rule']=='market')
        self.assertTrue(any(x['source'].endswith('SalesRestrictionType[1]') for x in market['evidence'][0]['fields']))


class IdentityTrace(unittest.TestCase):
    def test_local_alias_filter_and_component_evidence(self):
        data=with_ids([[GLN],[GLN,('01','Warehouse','A-16')]])
        self.assertEqual(len(evaluate(data,'US',date(2016,1,2),supplier='A-16')['conflicts']),1)
        self.assertEqual(len(evaluate(data,'US',date(2016,1,2),supplier='a-16')['conflicts']),0)
        r=snapshot(with_ids([[GLN,LOCAL],[GLN2,LOCAL]]))
        notice,=r['notices']
        origins=[f['source'] for f in notice['fields'] if f['value'] in {GLN[2],GLN2[2]}]
        self.assertTrue(any('SupplyDetail[1]' in src for src in origins))
        self.assertTrue(any('SupplyDetail[2]' in src for src in origins))
