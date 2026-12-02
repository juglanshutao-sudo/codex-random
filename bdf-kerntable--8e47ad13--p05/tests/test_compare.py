import unittest
from compare_pairs import differences
from test_program import fixture
from tfmpairs import Font


class Changes(unittest.TestCase):
    def test_relocated_instruction_does_not_change_rule(self):
        first = Font(fixture([(128,66,128,0)], entry=0))
        relocated = Font(fixture([(129,0,0,1),(128,66,128,0)], entry=0))
        self.assertEqual(list(differences(first, relocated)), [])

    def test_replacement_and_missing_rule(self):
        first = Font(fixture([(128,66,128,0)], entry=0))
        second = Font(fixture([(128,67,0,65)], entry=0))
        rows = list(differences(first, second))
        self.assertEqual([r[:4] for r in rows], [(65,66,"KRN -1234/1048576",""),(65,67,"","LIG 65")])
