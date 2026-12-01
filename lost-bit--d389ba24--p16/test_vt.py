import unittest
from oracle import all_words, descendants
from vt import Codebook, decode, verify


class VTTests(unittest.TestCase):
    def test_independent_deletion_oracle(self):
        for n in range(1, 12):
            parents = descendants(n)
            for (a, received), candidates in parents.items():
                c = decode(n, a, received)
                self.assertTrue(verify(c))
                self.assertEqual(candidates, {c["codeword"]:list(range(c["first_position"], c["last_position"]+1))})

    def test_all_ranks(self):
        for n in range(1, 10):
            groups = [[] for _ in range(n+1)]
            for w in all_words(n):
                groups[sum(i*int(b) for i,b in enumerate(w,1)) % (n+1)].append(w)
            for a, group in enumerate(groups):
                book = Codebook(n,a)
                self.assertEqual(book.size, len(group))
                for k,w in enumerate(group):
                    self.assertEqual(book.unrank(k),w)
                    self.assertEqual(book.rank(w),k)

    def test_empty_and_ambiguous(self):
        self.assertEqual(decode(1,1,"")["codeword"], "1")
        c = decode(4,0,"111")
        self.assertEqual((c["first_position"], c["last_position"]), (1,4))
        for field, value in (("last_position",3),("received","110"),("a",3),
                             ("weight",True),("codeword","1011"),("deficiency",13)):
            with self.assertRaises(ValueError):
                verify({**c, field:value})

    def test_invalid(self):
        for args in ((0,0,""),(1,2,""),(2,1,"x"),(4,0,"0110")):
            with self.assertRaises(ValueError): decode(*args)
        with self.assertRaises(ValueError): Codebook(4,0).unrank(-1)
        with self.assertRaises(ValueError): Codebook(4,0).rank("1000")
        with self.assertRaises(ValueError): Codebook(257,0)

    def test_large_index(self):
        book = Codebook(256,173)
        index = book.size-4
        w = book.unrank(index)
        self.assertEqual(book.rank(w), index)
        self.assertEqual(decode(256,173,w[1:])["codeword"], w)


if __name__ == "__main__":
    unittest.main()
