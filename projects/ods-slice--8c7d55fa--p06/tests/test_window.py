import unittest

from ods_slice import Window, clipped, address


class WindowTests(unittest.TestCase):
    def test_far_corner(self):
        box = Window.parse("xfc1048575:XFD1048576")
        self.assertEqual(list(clipped(1, 1_048_576, box.top, box.bottom)), [1048575, 1048576])
        self.assertEqual(list(clipped(1, 16_384, box.left, box.right)), [16383, 16384])
        self.assertEqual(address(box.bottom, box.right), "XFD1048576")

    def test_bad_bounds(self):
        for raw in ("B2:A2", "A0", "1A", "A1:XFD1048576", "A:A", "A01", "A1:"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                Window.parse(raw)
