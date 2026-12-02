import unittest

from replenishment import Policy, decide, quantity, units


class PurchaseMath(unittest.TestCase):
    def test_supplier_minimum_after_fractional_pack_conversion(self):
        policy = Policy('A', 'GASKET', 'Supply 1', 'm', 'roll',
                        quantity('2.5'), 4, quantity('4.5'), quantity('5'), quantity('10'))
        result = decide(policy, quantity('5'), quantity('6'))
        self.assertEqual(result['available'], '3.5')
        self.assertEqual(result['packs_to_target'], 3)
        self.assertEqual(result['order_packs'], 4)
        self.assertEqual(result['after_receipt'], '13.5')
        self.assertEqual(result['above_target'], '3.5')

    def test_equal_threshold_holds_even_with_supplier_minimum(self):
        policy = Policy('A', 'B', 'C', 'ea', 'box', quantity('12'), 100,
                        quantity('8'), quantity('8'), quantity('25'))
        result = decide(policy, 0, 0)
        self.assertEqual((result['decision'], result['order_packs']), ('hold', 0))

    def test_format_preserves_small_negative_and_large_exact_decimal(self):
        self.assertEqual(units(-quantity('0.000004')), '-0.000004')
        text = '123456789012345678.987654'
        self.assertEqual(units(quantity(text)), text)
