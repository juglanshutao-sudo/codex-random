import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import clock_splice as cs


def header(local="00:00:00.000", raw=0):
    return f"WEBVTT\nX-TIMESTAMP-MAP=MPEGTS:{raw},LOCAL:{local}\n\n"


class StitchTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)

    def playlist(self, texts):
        lines = ["#EXTM3U", "#EXT-X-TARGETDURATION:4", "#EXT-X-VERSION:3"]
        for n, text in enumerate(texts):
            name = f"s{n}.vtt"
            (self.base / name).write_text(text, encoding="utf-8")
            lines += ["#EXTINF:4,", name]
        p = self.base / "test.m3u8"
        p.write_text("\n".join(lines + ["#EXT-X-ENDLIST", ""]))
        return p

    def test_dups_as_multiset_and_independent_settings_order(self):
        a = "00:00:03.000 --> 00:00:05.000 line:80% align:start\n再听。\n"
        b = a.replace("line:80% align:start", "align:start line:80%")
        playlist = self.playlist([header() + a + "\n" + a,
                                  header("14:00:00.000", 4536000000) + b + "\n" + b.replace("align:start","align:end")])
        vtt, ledger = cs.reconstruct(playlist)
        self.assertEqual(len(ledger["cues"]), 3)
        self.assertEqual(ledger["copies_removed"], 1)
        self.assertIn("line:80% align:start\n再听。", vtt)
        self.assertEqual(ledger["cues"][0]["start_ticks"], 270000)

    def test_relabel_whole_local_clock_beyond_half_period(self):
        a = "00:00:03.000 --> 00:00:05.000\nacross\n"
        b = "14:00:03.000 --> 14:00:05.000\nacross\n"
        path = self.playlist([header() + a + "\n" + a, header(local="14:00:00.000") + b])
        _, ledger = cs.reconstruct(path)
        self.assertEqual([c["start_ticks"] for c in ledger["cues"]], [270000, 270000])
        self.assertEqual(ledger["copies_removed"], 1)

    def test_original_demo(self):
        vtt, ledger = cs.reconstruct(ROOT / "examples/tide-clock/index.m3u8")
        self.assertEqual([s["epoch"] for s in ledger["segments"]], [0, 1, 1])
        self.assertEqual([(c["start_ticks"], c["end_ticks"]) for c in ledger["cues"]],
                         [(292500,427500), (450000,495000), (675000,765000), (990000,1057500)])
        _, parsed = cs.parse_fragment(vtt)
        self.assertEqual([c.start for c in parsed], [3250,5000,7500,11000])
        self.assertEqual(parsed[0].identifier, "bell")
        self.assertEqual(parsed[0].payload, "<v 阿澜>潮位又涨了一格。\n听，岸上的钟响了。")
        self.assertEqual(ledger["copies_removed"], 2)

    def test_1372_segment_incident(self):
        first = 8151324480
        raw = [(first + i * 360000) % cs.PERIOD for i in range(1372)]
        self.assertEqual([raw[i] for i in (0,1218,1219,1371)],
                         [8151324480,8589804480,229888,54949888])
        texts = [header(raw=t) for t in raw]
        texts[-1] += "00:00:00.740 --> 00:00:02.000\n原创测试文本\n"
        vtt, ledger = cs.reconstruct(self.playlist(texts))
        self.assertEqual(ledger["segments"][1219]["epoch"], 1)
        self.assertIn("01:31:24.740 --> 01:31:26.000", vtt)
        self.assertEqual(ledger["cues"][0]["start_ticks"], 493626600)

    def test_origin_and_half_up(self):
        path = self.playlist([header(raw=100) + "00:00:00.000 --> 00:00:00.001\na\n"])
        vtt, ledger = cs.reconstruct(path, origin_pts=55)
        self.assertIn("00:00:00.001 --> 00:00:00.002", vtt)
        self.assertEqual(ledger["cues"][0]["start_ticks"],45)
        with self.assertRaisesRegex(cs.InputError, "precedes"):
            cs.reconstruct(path, origin_pts=101)

    def test_default_map_and_half_period(self):
        vtt, ledger = cs.reconstruct(self.playlist(["WEBVTT\n\n"]))
        self.assertEqual(vtt, "WEBVTT\n\n")
        self.assertEqual(ledger["segments"][0]["source"], "RFC-zero")
        with self.assertRaisesRegex(cs.InputError, "half-period"):
            cs.reconstruct(self.playlist([header(), header(raw=1 << 32)]))

    def test_invalid_segments(self):
        for text in ("", "WEBVTT\nX-TIMESTAMP-MAP=MPEGTS:42\n",
                     header(raw=cs.PERIOD), header() + "STYLE\n::cue {color:cyan;}\n",
                     header() + "00:00:03.000 --> 00:00:02.000\nz\n"):
            with self.subTest(text=text), self.assertRaises(cs.InputError):
                cs.reconstruct(self.playlist([text]))

    def test_errors_leave_no_bundle(self):
        p = self.playlist([header()])
        for fragment in ("#EXT-X-DISCONTINUITY\ns0.vtt", "https://example.com/s.vtt", "../secrets.vtt"):
            with self.subTest(fragment=fragment):
                p = self.playlist([header()])
                p.write_text(p.read_text().replace("s0.vtt",fragment))
                output = self.base / "new"
                proc = subprocess.run([sys.executable, ROOT / "clock_splice.py", p, output],
                                      capture_output=True, text=True)
                self.assertEqual(proc.returncode, 2)
                self.assertNotIn("Traceback", proc.stderr)
                self.assertFalse(output.exists())

    def test_output_is_not_replaced(self):
        p = self.playlist([header()])
        bundle = self.base / "out"
        cs.publish(bundle, *cs.reconstruct(p))
        before = (bundle / "ledger.json").read_bytes()
        with self.assertRaisesRegex(cs.InputError, "already exists"):
            cs.publish(bundle, "", {})
        self.assertEqual(before, (bundle / "ledger.json").read_bytes())


if __name__ == "__main__":
    unittest.main()
