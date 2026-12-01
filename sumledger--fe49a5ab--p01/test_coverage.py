import unittest
import sumledger

class ProtocolCoverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(sumledger.sweep())

    def test_incomplete_protocol(self):
        with self.assertRaisesRegex(ValueError, "incomplete"):
            sumledger.summarize([r for r in self.rows if r["scale"]==0])

    def test_duplicate_despite_original_row_count(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            sumledger.summarize(self.rows[:-1] + [self.rows[0]])
