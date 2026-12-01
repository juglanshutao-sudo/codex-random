import unittest
from reconcile import Entry, reconcile

class TranslationCarryover(unittest.TestCase):
    def test_exact_context_and_plural_shape(self):
        old = [
            Entry("Open", context="verb", translations={0:"Otwórz"}),
            Entry("Open", context="adj", translations={0:"Otwarty"}),
            Entry("File", plural="Files", translations={0:"Plik",1:"Pliki",2:"Plików"}),
        ]
        fresh = [Entry("Open", context="adj"), Entry("Open", context="verb"),
                 Entry("File", plural="All files")]
        result, counts = reconcile(fresh, old, 3)
        self.assertEqual([e.translations for e in result],
                         [{0:"Otwarty"}, {0:"Otwórz"}, {0:"",1:"",2:""},
                          {0:"Plik",1:"Pliki",2:"Plików"}])
        self.assertTrue(result[3].obsolete)
        self.assertEqual(counts, dict(matched=2, new=1, retired=1))
