import unittest
from fractions import Fraction as F
from pathlib import Path
from tempfile import TemporaryDirectory
from tickcarry import Packet, read_plan, trace


class SourceEdits(unittest.TestCase):
    def test_half_sample_trim(self):
        # 48000 Hz / 96k frames/s = 1/2 sample per frame.
        fresh = Packet("shot", 1, F(96000))
        trimmed = Packet("shot", 1, F(96000), F(1, 96000))
        for packet, width in ((fresh, 1), (trimmed, 0)):
            r, = trace([packet], 48000, "clip_reset", "independent")
            self.assertEqual((r["samples"], r["oracle"], r["grid_error"]), (width, width, 0))

    def test_explicit_reentry_with_equal_label_and_repacketization(self):
        # Arbitrary trimmed points, different timebases, same asset name.
        rate = 44100
        start = F(17, 137)
        next_start = F(1501, 24000)
        fps, fps2 = F(30000, 1001), F(60)
        whole = [Packet("A", 9, fps, start), Packet("A", 7, fps2, next_start)]
        split = [Packet("A", 2, fps, start), Packet("A", 7, fps),
                 Packet("A", 3, fps2, next_start), Packet("A", 4, fps2)]
        def boundaries(packets):
            return [(r["end"], r["oracle"]) for r in trace(packets, rate, "clip_reset", "independent")]
        def rounded(t):
            return (t + F(1, 2)).__floor__()
        want = []
        shift = 0
        for start_sec, length, frame_rate in ((start, 9, fps), (next_start, 7, fps2)):
            for k in range(1, length+1):
                end = shift + rounded((start_sec + k/frame_rate) * rate) - rounded(start_sec * rate)
                want.append((end, end))
            shift = want[-1][0]
        self.assertEqual(boundaries(whole), want)
        self.assertEqual(boundaries(split), want)
        for packets in (whole, split):
            rows = trace(packets, rate, "carry", "continuous")
            self.assertTrue(all(r["grid_error"] == 0 for r in rows))

    def test_csv_and_origin_errors(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/"edits.csv"
            p.write_text("clip,frames,fps,source_in\nA,1,2,1/2\nA,1,2,\n")
            self.assertEqual([q.source_in for q in read_plan(p)], [F(1,2), None])
            for row in ("A,1,2,-1/2", "A,1,2,1/0", "A,1,2,no", "A,1,2", "A,1,2,,"):
                p.write_text("clip,frames,fps,source_in\n"+row+"\n")
                with self.assertRaises(ValueError):
                    read_plan(p)
            p.write_text("clip,frames,fps\nA,1,2,1/2\n")
            with self.assertRaises(ValueError):
                read_plan(p)
