import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]

class Workflow(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.base = Path(self.directory.name)
        self.src = self.base / "frames"
        self.src.mkdir()
        for n, value in [(10, 200), (2, 40), (1, 20)]:
            im = Image.new("RGB", (4, 3))
            im.putdata([(value, x*20, y*30) for y in range(3) for x in range(4)])
            im.save(self.src / f"pose{n}.png")
        self.path = self.base / "path.json"
        self.path.write_text(json.dumps({"width":5,"knots":[[0,0,1,0],[0.5,1,0,1],[1,0,0,1]]}))
        self.out = self.base / "print"
    def cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "ballet.py"), *map(str,args)],
                              capture_output=True, text=True)
    def scan(self):
        return self.cli("scan", self.src, self.path, self.out)
    def test_reload_png_and_csv(self):
        result = self.scan()
        self.assertEqual(result.returncode, 0, result.stderr)
        with Image.open(self.out / "print.png") as im:
            self.assertEqual(im.size, (5,3))
            self.assertEqual([im.getpixel((x,0))[0] for x in range(5)], [20,40,200,40,20])
            self.assertEqual([im.getpixel((0,y))[1] for y in range(3)], [60,40,0])
        with (self.out/"map.csv").open() as handle:
            rows=list(csv.DictReader(handle))
        self.assertEqual([r["filename"] for r in rows], ["pose1.png","pose2.png","pose10.png","pose2.png","pose1.png"])
        self.assertNotEqual(self.scan().returncode, 0)
        self.assertTrue((self.out / "print.png").exists())
    def test_bad_path_leaves_no_edition(self):
        self.path.write_text('{"width":2,"knots":[[0,0,0,0],[0,1,1,1]]}')
        result = self.scan()
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("Traceback", result.stderr)
        self.assertFalse(self.out.exists())
    def test_bad_source_leaves_no_edition(self):
        Image.new("RGB", (2,3)).save(self.src/"pose10.png")
        result = self.scan()
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.out.exists())
    def test_score_replay(self):
        score = json.loads((ROOT/"examples/dance.json").read_text())
        score.update({"frames":8,"width":160,"height":120})
        fp = self.base/"dance.json"
        fp.write_text(json.dumps(score))
        movies = []
        for i in range(2):
            target = self.base/f"dance{i}.gif"
            result = self.cli("dance", fp, target)
            self.assertEqual(result.returncode, 0, result.stderr)
            movies.append(target.read_bytes())
        self.assertEqual(*movies)
        with Image.open(self.base/"dance0.gif") as im:
            self.assertEqual(im.n_frames, 8)
            im.seek(1)
            self.assertEqual(im.size, (160,120))
        result = self.cli("scan", self.base/"dance0.gif", self.path, self.out)
        self.assertEqual(result.returncode, 0, result.stderr)
