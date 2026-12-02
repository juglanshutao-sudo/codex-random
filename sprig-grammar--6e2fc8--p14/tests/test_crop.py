import unittest
import sprig


class CropEvidence(unittest.TestCase):
    def test_classify_transformed_cubic_and_identify_source(self):
        grammar = sprig.parse('''title Proof
paper 20 20 #eeeeee
ink blue #006699
shape petal M 0 0 C 2 -4 8 -4 10 0 Q 5 3 0 0 Z
start sheet
rule sheet 1
  mark petal blue 5 5 0 1 1
  mark petal blue 22 5 0 1 1
  mark petal blue 10 17 90 1 1
''')
        _, stats = sprig.expand(grammar, 17, 12, 20)
        crop = stats['page_fit']
        self.assertEqual(crop['counts'], {'inside': 1, 'outside': 1, 'possible_bleed': 1})
        self.assertEqual([(r['line'],r['status']) for r in crop['examples']], [(8,'outside'),(9,'possible_bleed')])
        self.assertEqual(crop['examples'][1]['bounds_mm'], [7.0,17.0,14.0,27.0])

    def test_empty_rule_has_defined_crop_counts(self):
        g = sprig.parse('title Empty\npaper 12 10 #ffffff\nstart rest\nrule rest 1\n')
        _, stats = sprig.expand(g, 1, 2, 2)
        self.assertEqual(sum(stats['page_fit']['counts'].values()),0)
