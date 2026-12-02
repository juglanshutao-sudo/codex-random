import unittest
from itertools import groupby
from exif_frames import Frame, map_shapes


def runs(pixels):
    result = [sum(1 for _ in group) for _, group in groupby(pixels)]
    return ([0] if pixels[0] else []) + result


def decode(counts):
    return [index % 2 for index, count in enumerate(counts) for _ in range(count)]


class MaskOrientation(unittest.TestCase):
    def test_eight_orientations(self):
        pixels = [1,0,1,0,0,0,1,1,0,1,0,0,1,1,1]
        for orientation in range(1,9):
            frame = Frame(5,3,orientation)
            annotation = {"segmentation":{"size":[3,5],"counts":runs(pixels)}}
            map_shapes(annotation,frame)
            out = annotation["segmentation"]
            w,h = frame.output_size
            expected = [0] * (w*h)
            for x in range(5):
                for y in range(3):
                    u,v = frame.point(x,y,pixel=True)
                    expected[u*h+v] = pixels[x*3+y]
            self.assertEqual(out,{"size":[h,w],"counts":runs(expected)})
            map_shapes(annotation,frame.reverse())
            self.assertEqual(decode(annotation["segmentation"]["counts"]),pixels)

    def test_single_color_and_invalid_runs(self):
        for counts in ([6],[0,6]):
            a={"segmentation":{"size":[2,3],"counts":counts}}
            map_shapes(a,Frame(3,2,7))
            self.assertEqual(a["segmentation"],{"size":[3,2],"counts":counts})
        for counts in ([5], [7], [-1,7], [True,5], "compressed"):
            with self.assertRaises(ValueError):
                map_shapes({"segmentation":{"size":[2,3],"counts":counts}},Frame(3,2,8))
