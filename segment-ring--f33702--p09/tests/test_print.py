import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ringplan import Board, Ring, allocate, parse
from tiles import make_pdf, pages_for

ROOT = Path(__file__).resolve().parents[1]


class PhysicalOutput(unittest.TestCase):
    def test_exact_decimal_board_trims(self):
        # Measured board 54.736 - 2*0.35 = 54.036 mm, exactly the billed batch length.
        board = Board("B","ash",54.736,10,1,.35)
        ring = Ring("foot","ash",4,10,0,1,0,0)
        self.assertEqual(board.capacity, 54036)
        self.assertEqual(allocate([ring],[board],.5)[0][ring],((0,4),))

    def test_tiles_and_vector_offsets(self):
        _, rings, _ = parse(json.loads((ROOT/"examples/wide-rim.json").read_text()))
        self.assertEqual(pages_for(rings[0]), (2,2))
        payload = make_pdf(rings[0])
        self.assertEqual(payload, (ROOT/"examples/wide-rim-A4.pdf").read_bytes())
        data = payload.decode("latin1")
        streams = re.findall(r"stream\n(.*?)endstream", data, re.S)
        self.assertEqual(len(streams),4)
        p = r"([\d.-]+) ([\d.-]+) m ([\d.-]+) ([\d.-]+) l ([\d.-]+) ([\d.-]+) l ([\d.-]+) ([\d.-]+) l h B"
        faces = [re.findall(p,s) for s in streams]
        self.assertEqual([len(f) for f in faces],[18]*4)
        for col,row in ((1,0),(0,1),(1,1)):
            for first,next_page in zip(faces[0],faces[row*2+col]):
                for j,(a,b) in enumerate(zip(first,next_page)):
                    self.assertAlmostEqual(float(b)-float(a),232*row if j%2 else -176*col,places=6)
        start = int(re.search(r"startxref\n(\d+)",data).group(1))
        self.assertTrue(data[start:].startswith("xref\n"))
        for n, offset in enumerate(re.findall(r"(\d{10}) 00000 n ",data),1):
            self.assertTrue(data[int(offset):].startswith(f"{n} 0 obj\n"))

    def test_pdf_cli_and_limits(self):
        with tempfile.TemporaryDirectory() as directory:
            dest = Path(directory)/"packet.pdf"
            cmd=[sys.executable,"-B",str(ROOT/"tiles.py"),str(ROOT/"examples/copper-beech.json")]
            self.assertEqual(subprocess.run([*cmd,"belly",dest],capture_output=True).returncode,0)
            raw=dest.read_bytes()
            self.assertEqual(len(re.findall(rb"/Type /Page\b",raw)),1)
            self.assertEqual(subprocess.run([*cmd,"unknown",dest],capture_output=True).returncode,2)
            self.assertEqual(subprocess.run([*cmd,"lip",dest],capture_output=True).returncode,2)
            self.assertEqual(raw,dest.read_bytes())
        with self.assertRaisesRegex(ValueError,"100-page"):
            make_pdf(Ring("giant","ash",4,5000,64,1,0,0))
