import unittest

from kin import audit


def check(lines):
    raw = ('0 HEAD\n1 GEDC\n2 VERS 7.0\n'+lines+'\n0 TRLR\n').encode()
    return next(f for f in audit(raw)['findings'] if f['code']=='ANCESTRY_CYCLE')


class WitnessTests(unittest.TestCase):
    def test_qualified_vs_one_sided(self):
        common = '0 @P@ INDI\n1 FAMS @F@\n1 FAMC @F@\n2 STAT DISPROVEN\n2 PEDI BIRTH\n0 @F@ FAM\n1 CHIL @P@'
        weak = check(common)
        self.assertEqual(weak['basis'],'includes-one-sided')
        self.assertFalse(weak['hops'][1]['reciprocal'])
        strong = check(common+'\n1 WIFE @P@')
        self.assertEqual(strong['basis'],'reciprocal-qualified')
        self.assertEqual(strong['hops'][0]['claims'][0]['qualifiers'][0],dict(tag='STAT',value='DISPROVEN',line=7))
        adopted = common.replace('0 @F@ FAM', '1 FAMC @F@\n2 PEDI ADOPTED\n2 STAT PROVEN\n0 @F@ FAM')+'\n1 WIFE @P@'
        self.assertEqual(check(adopted)['basis'],'reciprocal-uncontested')

    def test_select_supported_cycle_inside_larger_group(self):
        body = '''0 @I1@ INDI
1 FAMS @A@
1 FAMC @B@
0 @I2@ INDI
1 FAMS @B@
1 FAMC @B@
0 @A@ FAM
1 CHIL @I2@
0 @B@ FAM
1 WIFE @I2@
1 CHIL @I2@'''
        f = check(body)
        self.assertEqual(f['component'],['@A@','@B@','@I1@','@I2@'])
        self.assertEqual(f['path'],['@B@','@I2@','@B@'])
        self.assertEqual(f['basis'],'reciprocal-uncontested')
