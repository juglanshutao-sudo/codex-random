import math
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree as ET

import ramp_porter as rp


def row(curve=0, mode=0, middle=0.5, left="0 0 0 1", right="1 1 1 1"):
    return f"0 {middle} 1 {left} {right} {curve} {mode}"


def ggr(*rows):
    return ("GIMP Gradient\n"+str(len(rows))+"\n"+"\n".join(rows)+"\n").encode()


def sample(row_text, x):
    return rp.parse(ggr(row_text), "test")[1][0].sample(x)


class SourceBehavior(unittest.TestCase):
    def test_six_curves(self):
        golden = (0.25, 0.25, (2-math.sqrt(2))/4, math.sqrt(7)/4, 1-math.sqrt(15)/4, 0)
        for curve, value in enumerate(golden):
            with self.subTest(curve=curve):
                self.assertAlmostEqual(sample(row(curve),0.25)[0], value)
        self.assertAlmostEqual(sample(row(1,middle=0.25),0.0625)[0],0.25)
        self.assertAlmostEqual(sample(row(middle=0.2),0.6)[0],0.75)

    def test_direction_and_equal_hue_full_turn(self):
        for mode, color in ((1,(1,1,0)),(2,(1,0,1))):
            rgb = sample(row(mode=mode,left="1 0 0 1",right="1 0 0 1"),1/6)
            for a,b in zip(rgb,color):
                self.assertAlmostEqual(a,b)
        for mode, mid in ((1,(1,1,0)), (2,(0,0,1))):
            rgb = sample(row(mode=mode,left="1 0 0 1",right="0 1 0 1"),0.5)
            for a,b in zip(rgb,mid):
                self.assertAlmostEqual(a,b)

    def test_alpha(self):
        self.assertEqual(sample(row(left="1 0 0 0",right="0 0 1 1"),0.25),(0.75,0,0.25,0.25))

    def test_invalid_inputs(self):
        for body in [ggr(row().replace("0 0.5","0.1 0.5")),ggr(row(middle="nan")),
                     ggr(row(curve=6)),ggr(row(mode=3)),ggr(row()+" 1 0"),ggr(row()+" 0"),
                     ggr(row().replace(" 1 0 0 0"," 0.8 0 0 0")),
                     ggr(row(right="1 1 inf 0")),b"GIMP Gradient\n2\n"+row().encode()]:
            with self.subTest(body=body), self.assertRaises(ValueError):
                rp.parse(body,"broken")

    def test_edge_on_both_sides_after_reopening(self):
        _, segs = rp.parse(ggr("0 .2 .4 0 0 0 1 1 0 0 1 5 0",
                               ".4 .8 1 0 1 0 1 0 0 1 1 5 0"),"phase")
        saved = rp.read_stops(rp.make_svg("phase",rp.stops_for(segs,1,64)))
        pos = [x for x,c in saved]
        for x, before, after in [(.2,(0,0,0),(1,0,0)),(.4,(1,0,0),(0,1,0)),(.8,(0,1,0),(0,0,1))]:
            self.assertEqual(rp.svg_sample(saved,pos,math.nextafter(x,0))[:3],before)
            self.assertEqual(rp.svg_sample(saved,pos,x)[:3],after)

    def test_output_failure_and_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp)/"source.ggr", Path(tmp)/"out"
            src.write_bytes(ggr(row(curve=2)))
            with self.assertRaisesRegex(ValueError,"stop limit"):
                rp.export(src,dst,0.5,2)
            self.assertFalse(dst.exists())
            report = rp.export(src,dst,0.5,1000)
            self.assertLessEqual(report["audit"]["max_error_codes"],0.5)
            self.assertEqual(ET.parse(dst/"gradient.svg").getroot().tag,"{"+rp.NS+"}svg")
            with self.assertRaisesRegex(ValueError,"already exists"):
                rp.export(src,dst,0.5,1000)

    def test_original_workflow(self):
        source = Path(__file__).resolve().parents[1]/"examples/quayside.ggr"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"fresh"
            report = rp.export(source,out,1,4096)
            self.assertLess(report["audit"]["max_error_codes"],1)
            self.assertEqual((out/"gradient.svg").read_bytes(), (source.parent/"quayside/gradient.svg").read_bytes())


if __name__ == "__main__":
    unittest.main()
