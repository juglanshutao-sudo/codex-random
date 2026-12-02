import unittest

from tableau import forward, reverse


class Premise(unittest.TestCase):
    def test_published_sage_word(self):
        word = [1, 3, 2, 2]
        pair = ([[1, 2, 2], [3]], [[1, 2, 4], [3]])
        self.assertEqual(forward(word), pair)
        self.assertEqual(reverse(*pair), word)

    def test_equal_letters_extend_the_row(self):
        self.assertEqual(forward(["A"] * 4), ([["A"] * 4], [[1, 2, 3, 4]]))
