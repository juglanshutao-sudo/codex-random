import csv
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image, ImageDraw

from bands import boxes_for_zone, propose
from scribe import ink_mask


class ProposalTests(unittest.TestCase):
    def test_blank_zone_and_neighbor_separation(self):
        image = Image.new("L",(160,80),255)
        self.assertEqual(boxes_for_zone(image,(0,0,160,80),15,ink_mask), [])
        pen=ImageDraw.Draw(image)
        for y in (10,30,50):
            pen.rectangle((11,y,81,y+6),fill=20)
            pen.rectangle((94,y+3,122,y+8),fill=20)
        left = boxes_for_zone(image,(5,1,88,70),20,ink_mask)
        right = boxes_for_zone(image,(89,1,140,70),20,ink_mask)
        self.assertEqual(left,[(11,y,82,y+7) for y in (10,30,50)])
        self.assertEqual(right,[(94,y+3,123,y+9) for y in (10,30,50)])

    def test_real_draft_roundtrip(self):
        root=Path(__file__).resolve().parents[1]
        demo=root/"evidence/proposals/draft"
        info=json.loads((demo/"proposal.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"draft"
            propose(demo/"source.jpg",out,info["page"],info["zones"],info["pitch"],ink_mask)
            self.assertEqual((out/"regions.csv").read_bytes(),(demo/"regions.csv").read_bytes())
            with (out/"regions.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))),8)
            with self.assertRaisesRegex(ValueError,"overlapping"):
                propose(demo/"source.jpg",Path(tmp)/"bad",info["page"],[[1,1,8,8],[2,2,9,9]],6,ink_mask)
            self.assertFalse((Path(tmp)/"bad").exists())
