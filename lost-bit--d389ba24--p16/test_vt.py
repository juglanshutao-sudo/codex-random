import unittest
from oracle import all_words, descendants
from vt import Codebook, class_size, decode, verify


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

    def test_channel_binding(self):
        context = (7, 2, "001110")
        self.assertTrue(verify(decode(*context), expected_input=context))
        for altered in ((7, 3, "001110"), (7, 2, "001100"), (6, 2, "00111")):
            receipt = decode(*altered)
            self.assertTrue(verify(receipt))
            with self.assertRaisesRegex(ValueError, "channel input"):
                verify(receipt, expected_input=context)

    def test_invalid(self):
        for args in ((0,0,""),(1,2,""),(2,1,"x"),(4,0,"0110")):
            with self.assertRaises(ValueError): decode(*args)
        with self.assertRaises(ValueError): Codebook(4,0).unrank(-1)
        with self.assertRaises(ValueError): Codebook(4,0).rank("1000")
        with self.assertRaises(ValueError): Codebook(257,0)

    def test_independent_count(self):
        for n in [*range(1, 49), 80, 224, 242, 256]:
            counts = Codebook(n, 0).rows[1]
            self.assertEqual(counts, [class_size(n, a) for a in range(n+1)])
        self.assertEqual(class_size(8191, 777), 1 << (8191-13))
        self.assertEqual(sum(class_size(999, a) for a in range(1000)), 1 << 999)
        with self.assertRaises(ValueError): class_size(10001, 0)

    def test_large_index(self):
        book = Codebook(256,173)
        index = book.size-4
        w = book.unrank(index)
        self.assertEqual(book.rank(w), index)
        self.assertEqual(decode(256,173,w[1:])["codeword"], w)


if __name__ == "__main__":
    unittest.main()
