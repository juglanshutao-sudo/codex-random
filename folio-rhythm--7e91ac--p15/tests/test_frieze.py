from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

from frieze import GROUPS, SVG, compile_edition, compose, orbit, path_data, read_motif

ROOT = Path(__file__).resolve().parents[1]
MOTIF = ROOT/"motifs"/"quince.svg"

class PressTests(unittest.TestCase):
    def test_four_signatures_at_most(self):
        expected = {
            "p1":{(1,1,0)}, "p11g":{(1,1,0),(1,-1,50)},
            "p1m1":{(1,1,0),(-1,1,0)}, "p11m":{(1,1,0),(1,-1,0)},
            "p2":{(1,1,0),(-1,-1,0)},
            "p2mg":{(1,1,0),(-1,1,0),(1,-1,50),(-1,-1,50)},
            "p2mm":{(1,1,0),(-1,1,0),(1,-1,0),(-1,-1,0)},
        }
        for name,group in GROUPS.items():
            transforms = set(orbit(group.generators))
            self.assertEqual(transforms,expected[name])
            self.assertEqual({compose(a,b) for a in transforms for b in transforms},transforms)

    def test_shapes_and_dimensions(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/"work"
            compile_edition(MOTIF,folder,17.5,111.75)
            self.assertEqual(len(list(folder.rglob("*.svg"))),15)
            for kind,width in (("units","17.5mm"),("strips","111.75mm")):
                for key in GROUPS:
                    doc = ET.parse(folder/kind/f"{key}.svg").getroot()
                    self.assertEqual((doc.get("width"),doc.get("height")),(width,"11.9mm"))
                    self.assertTrue(doc.findall(f".//{{{SVG}}}use"))
            with self.assertRaisesRegex(ValueError,"new output"):
                compile_edition(MOTIF,folder,18,105)

    def test_absolute_curves_and_closed_contours(self):
        for example in ["M 2 2 L 3 1 Z","M 2 2 C 3 1 5 1 6 4 Z M 1 2 Q 3 4 4 5 Z"]:
            self.assertEqual(path_data(example),example)
        for example in ["M 2 2 L 101 1 Z","M 2 2 Q 3 4 50 81 Z",
                        "M 2 2 L 3 2","M 2 2 M 3 1 Z","L 2 3 Z","M 1 2 Z",
                        "M 2 2 L 3e400 2 Z","M 2 2 l 2 3 z"]:
            with self.subTest(example=example), self.assertRaises(ValueError):
                path_data(example)

    def test_invalid_motif_never_publishes(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp)
            for i,text in enumerate([MOTIF.read_text().replace("#254a3d","url(#external)"),
                                     MOTIF.read_text().replace("<title>Quince</title>",""),
                                     MOTIF.read_text().replace("<desc>","<desc xmlns=\"else\">"),
                                     "<svg>"]):
                src = tmp/f"{i}.svg"
                src.write_text(text)
                result = subprocess.run([sys.executable,str(ROOT/"frieze.py"),str(src),str(tmp/"out")],capture_output=True)
                self.assertEqual(result.returncode,2)
                self.assertFalse((tmp/"out").exists())

    def test_faulty_dimensions(self):
        for pitch,length in [(float("nan"),100),(20,float("inf")),(9,50),(20,601)]:
            with self.assertRaises(ValueError):
                compile_edition(MOTIF,Path("unused"),pitch,length)

    def test_original_sources(self):
        for src in (ROOT/"motifs").glob("*.svg"):
            self.assertGreater(read_motif(src).paths.count("<path"),5)
