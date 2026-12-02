import unittest
from catalog import Catalog, integer_text, parse_rank
from itertools import product
from study import oracle


class CatalogTests(unittest.TestCase):
    def test_all_ranks_both_directions(self):
        for n in range(7):
            for symbols in product("ba",repeat=n):
                data = dict(alphabet="ba",stream="".join(symbols))
                c = Catalog(data)
                _, missing = oracle(**data)
                self.assertEqual(c.count[0],len(missing))
                for rank, word in enumerate(missing,1):
                    self.assertEqual("".join(c.select(rank)["absent"]),word)
                    self.assertEqual(c.locate(word),rank)

    def test_word_tokens(self):
        keys = ["读","读盘","🙂"," "]
        c = Catalog(dict(alphabet=keys,stream=keys))
        self.assertEqual(c.count[0],10)
        self.assertEqual(c.select(1)["absent"],["读","读"])
        self.assertEqual(c.locate([" "," "]),10)

    def test_invalid_selection(self):
        c = Catalog(dict(alphabet="ab",stream="ab"))
        for rank in (0,-1,4,True):
            with self.assertRaises(ValueError):
                c.select(rank)
        for word in ("a","ab","ax","aaaa"):
            with self.assertRaises(ValueError):
                c.locate(word)

    def test_unary_and_big_integers(self):
        c = Catalog(dict(alphabet="x",stream="x"*1500))
        self.assertEqual(c.count[0],1)
        self.assertEqual(c.locate("x"*1501),1)
        for bits in (1,2000,2001,17000):
            x = 2**bits-1
            self.assertEqual(parse_rank(integer_text(x)),x)
