import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import fitz
from PIL import Image
from src.press import palette, press, remove, verify

ROOT = Path(__file__).resolve().parents[1]


class ReductionTests(unittest.TestCase):
    def test_forbid_empty_nonbinary_and_outside_cuts(self):
        block = Image.new('1',(6,6))
        block.paste(255,(1,1,5,5))
        for bad in [Image.new('1',(6,6)), Image.new('L',(6,6),200),
                    Image.new('1',(7,6),255), Image.new('1',(6,6),255), block.copy()]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    remove(block,bad)

    def test_parent_block_immutable(self):
        b = Image.new('1',(4,4),255)
        cut = Image.new('1',(4,4))
        cut.putpixel((1,2),255)
        new = remove(b,cut)
        self.assertTrue(b.getpixel((1,2)))
        self.assertFalse(new.getpixel((1,2)))

    def test_bad_ink_input(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'inks.json'
            data=json.loads((ROOT/'inks.json').read_text())
            for corrupt in ('too_few','repeat','badhex'):
                change=json.loads(json.dumps(data))
                if corrupt=='too_few': change['inks'].pop()
                if corrupt=='repeat': change['inks'][2]['color']=change['paper']
                if corrupt=='badhex': change['paper']='orange'
                p.write_text(json.dumps(change))
                with self.subTest(corrupt=corrupt), self.assertRaises(ValueError): palette(p)

    def test_files_and_tampering(self):
        with TemporaryDirectory() as td:
            out=Path(td)/'a new edition'
            spec=ROOT/'inks.json'
            report=press(out,1,spec)
            self.assertEqual(report,verify(out,spec))
            self.assertTrue(all(s['restored_pixels']==0 for s in report['states']))
            for name,mode,color in [('blocks/2.png','1',255),('proofs/1.png','RGB',(0,0,0)),
                                    ('impressions/4.png','RGB',(0,0,0)),('cuts/1-to-2.png','1',255)]:
                filepath=out/name
                content=filepath.read_bytes()
                with Image.open(filepath) as image:
                    changed=image.copy()
                changed.putpixel((0,0),color)
                changed.save(filepath)
                with self.subTest(name=name), self.assertRaises(ValueError):
                    verify(out,spec)
                filepath.write_bytes(content)

    def test_visible_pdf_overlay_and_white_margin(self):
        with TemporaryDirectory() as d:
            out=Path(d)/'edition'
            spec=ROOT/'inks.json'
            press(out,1,spec)
            filename=out/'last-market.pdf'
            with fitz.open(filename) as pdf:
                # White paper outside the physically smaller image is valid.
                pdf[0].draw_rect(fitz.Rect(2,2,20,20), color=None, fill=(1,1,1))
                pdf.saveIncr()
            verify(out,spec)
            normal=filename.read_bytes()
            for zone in ('complete','small'):
                with fitz.open(filename) as pdf:
                    box=pdf[0].rect if zone=='complete' else fitz.Rect(270,200,280,215)
                    pdf[0].draw_rect(box,color=None,fill=(1,1,1),overlay=True)
                    pdf.saveIncr()
                with self.subTest(zone=zone), self.assertRaisesRegex(ValueError,'visible PDF page'):
                    verify(out,spec)
                filename.write_bytes(normal)

    def test_new_action_bay_appears_with_each_pull(self):
        with TemporaryDirectory() as temp:
            out=Path(temp)/'proofs'
            press(out,1,ROOT/'inks.json')
            for stage in range(1,5):
                with Image.open(out/'impressions'/f'{stage}.png') as image:
                    for bay,x in enumerate((22,252,482,712),1):
                        patch=image.crop((x+7,368,x+207,545))
                        colors=patch.getcolors()
                        self.assertEqual(len(colors)>1,stage>=bay)
                        if stage==bay:
                            self.assertGreater(patch.width*patch.height-max(n for n,_ in colors),6000)

    def test_invalid_scale(self):
        with TemporaryDirectory() as d, self.assertRaises(ValueError):
            press(Path(d),0,ROOT/'inks.json')


if __name__ == '__main__':
    unittest.main()
