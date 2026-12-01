import io
import unittest
from engine import train
from workflow import make_sheet, apply_sheet

class Review(unittest.TestCase):
    def setUp(self):
        self.model = train([(['i','fly'], ['PRON','VERB'])])
        self.text = 'i fly\nwe fly'
        self.sheet = make_sheet(self.model, self.text)

    def test_require_decision_and_round_trip(self):
        with self.assertRaisesRegex(ValueError, 'unreviewed'):
            apply_sheet(self.model, self.text, self.sheet)
        sheet = self.sheet.splitlines()
        fields = sheet[2].split('\t')
        fields[4] = 'NOUN'
        sheet[2] = '\t'.join(fields)
        output = apply_sheet(self.model, self.text, '\n'.join(sheet), accept_rest=True)
        self.assertIn('1\ti\t_\tNOUN', output)
        self.assertIn('Review=Corrected', output)
        self.assertIn('Review=BatchAccepted', output)

    def test_reject_changed_source_model_and_truncation(self):
        for text, sheet in [('i fly', self.sheet), (self.text, self.sheet.replace('PRON','X')), (self.text, '\n'.join(self.sheet.splitlines()[:-1]))]:
            with self.assertRaises(ValueError):
                apply_sheet(self.model, text, sheet, accept_rest=True)
