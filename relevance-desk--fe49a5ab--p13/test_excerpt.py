import unittest
from desk import excerpt
from model import terms

class SourceExcerpt(unittest.TestCase):
    def test_end_of_document_contains_its_only_contribution(self):
        for spelling, term in [("cafe\u0301","café"), ("İstanbul","stanbul"), ("oﬃce","office")]:
            with self.subTest(spelling=spelling):
                text="Begin " + "plain "*70 + spelling
                self.assertIn(term,terms(excerpt(text,{term:1.0})))
