import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from catalog import catalog, section, load_image


class CatalogTests(unittest.TestCase):
    def test_loop_and_opening(self):
        closed = [[1, 1, 1], [1, 9, 1], [1, 1, 4]]
        opened = [[1, 9, 1], [1, 9, 1], [1, 1, 4]]
        self.assertEqual([(b["birth"], b["death"]) for b in catalog(closed)[1]], [(1, 9)])
        self.assertEqual(catalog(opened)[1], [])
        self.assertEqual(section(closed, 2)["holes"], [{"size": 1, "witness": [1, 1], "bounds": [1, 1, 1, 1]}])

    def test_closed_square_convention_and_birth(self):
        self.assertEqual(len(catalog([[0, 8], [8, 0]])[0]), 1)
        self.assertEqual(
            [(b["birth"], b["death"]) for b in catalog([[0, 8, 3]])[0]],
            [(0, None), (3, 8)],
        )

    def test_load_grayscale_png(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow is an optional PNG decoder")
        with TemporaryDirectory() as directory:
            path = Path(directory) / "image.png"
            source = Image.new("I;16", (2, 1))
            source.putpixel((0, 0), 4099)
            source.putpixel((1, 0), 52301)
            source.save(path)
            self.assertEqual(load_image(path), [[4099, 52301]])
            Image.new("RGB", (1, 1), "red").save(path)
            with self.assertRaisesRegex(ValueError, "grayscale"):
                load_image(path)

    def test_bad_pgm(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "image.pgm"
            for malformed in ("P2 2 1 255 1", "P2 2 1 255 1 1 1", "P2 1 1 255 256"):
                path.write_text(malformed)
                with self.assertRaises(ValueError):
                    load_image(path)

    def test_query_matches_bar_counts(self):
        image = [[0, 2, 0, 2], [2, 8, 2, 7], [0, 2, 0, 2], [2, 4, 2, 8]]
        bars = catalog(image)
        for level in range(-1, 10):
            at = section(image, level)
            for dimension, kind in enumerate(("components", "holes")):
                self.assertEqual(len(at[kind]), sum(b["birth"] <= level and
                    (b["death"] is None or level < b["death"]) for b in bars[dimension]))


if __name__ == "__main__":
    unittest.main()
