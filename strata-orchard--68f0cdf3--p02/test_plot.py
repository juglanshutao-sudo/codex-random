import importlib.util
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


@unittest.skipUnless(importlib.util.find_spec("matplotlib"), "optional Matplotlib figure check")
class FigureTest(unittest.TestCase):
    def test_custom_dimensions_and_budget(self):
        from plot import plot

        source = Path(__file__).parent / "evidence/custom/summary.csv"
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "figure.svg"
            plot(source, target)
            root = ET.parse(target).getroot()
        ns = "{http://www.w3.org/2000/svg}"
        words = [e.text for e in root.iter(ns+"text")]
        self.assertEqual(words.count("7"), 3)
        self.assertIn("d = 4", words)
        self.assertNotIn("d = 2", words)
        for share in (0, .5, 1):
            group = root.find(f".//*[@id='estimates-s{share:g}-d4']")
            self.assertIsNotNone(group)
            self.assertEqual(len(list(group.iter(ns+"use"))), 1)
