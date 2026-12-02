"""Small structural fixtures; offsets and expected control flow are hand-specified."""
import struct
import unittest

from tfmpairs import Font


def fixture(program, entry=1, kerns=(-1234,)):
    # Existing character slots A, B, C; A has the specified lig/kern entry.
    words = [struct.pack(">2i", 0, 10 << 20), bytes([1,0,1,entry,1,0,0,0,1,0,0,0]),
             struct.pack(">5i", 0, 1 << 19, 0, 0, 0), b"".join(bytes(p) for p in program),
             struct.pack(f">{len(kerns)}i", *kerns)]
    body = b"".join(words)
    return struct.pack(">12H", 6 + len(body)//4, 2, 65, 67, 2,1,1,1,
                       len(program), len(kerns), 0, 0) + body


class Program(unittest.TestCase):
    def test_restart_skip_stop_and_both_boundaries(self):
        program = [(255,240,0,0),(129,0,0,2),(1,66,0,67),(128,67,128,0),
                   (128,240,128,0),(255,0,0,3)]
        f = Font(fixture(program))
        self.assertEqual([s["pc"] for s in f.trace(65,"boundary")["steps"]], [1,2,4])
        self.assertEqual(f.trace(65,"boundary")["rule"]["kern_raw"], -1234)
        self.assertEqual(f.trace("boundary",67)["rule"]["kern_raw"], -1234)
        self.assertEqual(f.trace(65,67)["end"], "final comparison missed")
        self.assertEqual(f.trace(65,66)["rule"]["replacement"], 67)
        self.assertEqual({(r["left"],r["right"]) for r in f.pairs()}, {(65,66),(65,"boundary"),("boundary",67)})

    def test_halt_after_restart_does_not_restart_again(self):
        f = Font(fixture([(129,0,0,0)], entry=0))
        self.assertEqual([s["event"] for s in f.trace(65,65)["steps"]], ["restart -> 0","halt"])
        self.assertFalse(list(f.pairs()))

    def test_kern_index_uses_high_byte(self):
        f = Font(fixture([(128,66,129,0)], entry=0, kerns=[0]*256+[4321]))
        self.assertEqual(f.trace(65,66)["rule"]["kern_raw"], 4321)

    def test_bad_metric_values(self):
        for raw in (16 << 20, -(16 << 20) - 1):
            with self.assertRaisesRegex(ValueError, r"kern\[0\] at byte"):
                Font(fixture([(128, 66, 128, 0)], entry=0, kerns=[raw]))
        data = bytearray(fixture([(128, 66, 128, 0)], entry=0))
        struct.pack_into(">i", data, 44, 1)
        with self.assertRaisesRegex(ValueError, r"width\[0\] at byte 44"):
            Font(data)

    def test_all_ligature_operations(self):
        for op, name in ((0,"LIG"),(1,"LIG/"),(2,"/LIG"),(3,"/LIG/"),
                         (5,"LIG/>"),(6,"/LIG>"),(7,"/LIG/>"),(11,"/LIG/>>")):
            with self.subTest(op=op):
                rule = Font(fixture([(128,66,op,67)], entry=0)).trace(65,66)["rule"]
                self.assertEqual(rule["operation"], name)
                self.assertEqual(rule["keep_left"], name.startswith("/"))
                self.assertEqual(rule["keep_right"], name.rstrip(">").endswith("/"))
                self.assertEqual(rule["pass_over"], name.count(">"))

    def test_broken_programs_are_localized(self):
        for step, expected in [((0,66,0,65),"mismatch"),((129,0,0,1),"jump target"),
                               ((128,93,0,65),"right slot"),((128,66,0,93),"replacement"),
                               ((128,66,8,65),"opcode")]:
            with self.subTest(step=step), self.assertRaisesRegex(ValueError, expected):
                Font(fixture([step], entry=0))
        with self.assertRaisesRegex(ValueError,"char_info"):
            Font(fixture([(128,66,0,65)],entry=5))
        with self.assertRaisesRegex(ValueError,"incomplete"):
            Font(b"TFM")
