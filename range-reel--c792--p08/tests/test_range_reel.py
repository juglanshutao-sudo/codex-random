import hashlib
import json
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from range_reel import ReelError, Span, coverage, extract, parse, plan, select_window, verify

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "demo"


def playlist(body):
    return parse("#EXTM3U\n#EXT-X-VERSION:7\n#EXT-X-TARGETDURATION:12\n" + body + "\n#EXT-X-ENDLIST\n")


def segment(uri, spec=None):
    tags = ["#EXTINF:1,part"]
    if spec is not None:
        tags.append("#EXT-X-BYTERANGE:" + spec)
    return "\n".join([*tags, uri])


class Planning(unittest.TestCase):
    def test_localized_rfc8216_section_8_1(self):
        data = playlist("#EXTINF:9.009,\nfirst.ts\n#EXTINF:9.009,\nsecond.ts\n#EXTINF:3.003,\nthird.ts")
        result = plan(data)
        self.assertEqual([s["duration"] for s in result["segments"]], ["9.009", "9.009", "3.003"])
        self.assertEqual([s.span for s in data.segments], [Span(p + ".ts") for p in ("first", "second", "third")])
        self.assertIsNone(result["unique_bytes"])

    def test_real_muxer_offsets_and_periods(self):
        result = plan(parse((DEMO / "rundown.m3u8").read_text()))
        self.assertEqual([(r["start"], r["stop"]) for r in result["segments"]],
                         [(826, 9907), (9907, 18644), (18644, 27912)])
        self.assertEqual([s["sequence"] for s in result["segments"]], [70, 71, 72])
        self.assertEqual([s["discontinuity_sequence"] for s in result["segments"]], [5, 5, 6])
        self.assertEqual(result["maps"][0]["stop"], 826)
        self.assertEqual(result["unique_bytes"], 27912)

    def test_range_map_changes_never_supply_implicit_media_cursor(self):
        first = '#EXT-X-MAP:URI="file,1.mp4",BYTERANGE="2@2"'
        second = '#EXT-X-MAP:URI="init.mp4"'
        data = playlist("\n".join([first, segment("a", "7@12"), second, segment("./a", "5")]))
        self.assertEqual([s.init for s in data.segments], [Span("file,1.mp4", 2, 4), Span("init.mp4")])
        self.assertEqual(data.segments[1].span, Span("a", 19, 24))
        with self.assertRaisesRegex(ReelError, "previous media"):
            playlist(first + "\n" + segment("file,1.mp4", "3"))

    def test_immediate_predecessor(self):
        for body in ([segment("a", "3")],
                     [segment("a", "2@0"), segment("b", "1@0"), segment("a", "2")],
                     [segment("a"), segment("a", "3")]):
            with self.subTest(body=body), self.assertRaisesRegex(ReelError, "previous media"):
                playlist("\n".join(body))

    def test_window_after_discontinuity_retains_map_and_disjoint_bytes(self):
        full = parse((DEMO / "rundown.m3u8").read_text())
        window = select_window(full, "72")
        self.assertEqual((window.sequence, window.period), (72, 6))
        result = plan(window)
        self.assertEqual(result["unique_bytes"], 10094)
        self.assertEqual([(s["start"], s["stop"]) for s in result["physical"]], [(0, 826), (18644, 27912)])
        self.assertEqual(window.segments[0].init, full.segments[2].init)
        self.assertEqual([s.period for s in select_window(full, "71:72").segments], [5, 6])
        for selector in ["69", "72:73", "72:71", "72:", "-70", "71:72:73"]:
            with self.subTest(selector=selector), self.assertRaises(ReelError):
                select_window(full, selector)

    def test_out_of_order_overlap_and_full_file(self):
        spans = [Span("a", 7, 12), Span("a", 3, 8), Span("a", 12, 19), Span("a", 21, 22),
                 Span("b", 8, 9), Span("b"), Span("b", 1, 2)]
        self.assertEqual(coverage(spans), [Span("a", 3, 19), Span("a", 21, 22), Span("b")])

    def test_union_matches_independent_byte_set(self):
        gen = random.Random(8216)
        for _ in range(150):
            spans = [Span("p", a, a + gen.randrange(1, 20)) for a in gen.choices(range(40), k=15)]
            expected = {n for s in spans for n in range(s.start, s.stop)}
            merged = coverage(spans)
            self.assertEqual({n for s in merged for n in range(s.start, s.stop)}, expected)
            self.assertEqual(sum(s.stop - s.start for s in merged), len(expected))
            self.assertTrue(all(a.stop < b.start for a, b in zip(merged, merged[1:])))

    def test_invalid_ranges_and_unhandled_tags(self):
        bad = [segment("a", v) for v in ["0@0", "-1@0", "4@-1", "4@1@2", "1@18446744073709551616",
                                         "2@18446744073709551615", "7@"]]
        bad += ['#EXT-X-MAP:URI="a",BYTERANGE="4"\n' + segment("a", "1@4"),
                '#EXT-X-MAP:URI="a",URI="b"\n' + segment("a"), "#EXT-X-STREAM-INF:BANDWIDTH=1\na",
                '#EXT-X-KEY:METHOD=AES-128,URI="k"\n' + segment("a"), "#EXTINF:1,"]
        for body in bad:
            with self.subTest(body=body), self.assertRaises(ReelError):
                playlist(body)

    def test_local_names_and_offline_rules(self):
        self.assertEqual(playlist(segment("sub/../%E6%B5%8B.ts")).segments[0].span, Span("测.ts"))
        for uri in ["../a", "%2e%2e/a", "//example.org/f", "https://x/f", "/a", "a?q", "a#f", "%00", "%z5"]:
            with self.subTest(uri=uri), self.assertRaises(ReelError):
                playlist(segment(uri))

    def test_endlist_may_precede_segments(self):
        data = parse("#EXTM3U\n#EXT-X-ENDLIST\n#EXTINF:1,\na.ts\n#EXT-X-TARGETDURATION:1")
        self.assertEqual(data.segments[0].span, Span("a.ts"))


class Materialization(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "result"

    def test_fragment_bytes_and_ledger(self):
        data = parse((DEMO / "rundown.m3u8").read_text())
        ledger = extract(data, DEMO, self.out)
        original = (DEMO / "reel.mp4").read_bytes()
        files = [(self.out / f["file"]).read_bytes() for f in ledger["files"]]
        self.assertEqual(b"".join(files), original)
        self.assertEqual([f["sha256"] for f in ledger["files"]], [hashlib.sha256(b).hexdigest() for b in files])
        materialized = parse((self.out / "index.m3u8").read_text())
        self.assertEqual([(s.duration, s.title, s.period, s.number) for s in materialized.segments],
                         [(s.duration, s.title, s.period, s.number) for s in data.segments])
        self.assertEqual(json.loads((self.out / "plan.json").read_text()), ledger)

    def test_declared_independent_segments_survive(self):
        (self.root / "one.ts").write_bytes(b"one")
        data = playlist("#EXT-X-INDEPENDENT-SEGMENTS\n" + segment("one.ts"))
        extract(data, self.root, self.out)
        self.assertTrue(parse((self.out / "index.m3u8").read_text()).independent)

    def test_failed_read_leaves_no_output(self):
        (self.root / "a").write_bytes(b"12345")
        data = playlist(segment("a", "3@2") + "\n" + segment("a", "1"))
        with self.assertRaisesRegex(ReelError, "exceeds"):
            extract(data, self.root, self.out)
        self.assertFalse(self.out.exists())
        self.assertEqual([p.name for p in self.root.iterdir()], ["a"])

    def test_stray_symlink_and_existing_destination(self):
        src = self.root / "mirror"
        src.mkdir()
        (self.root / "outside").write_bytes(b"x")
        (src / "one.ts").symlink_to(self.root / "outside")
        data = playlist(segment("one.ts"))
        with self.assertRaisesRegex(ReelError, "nonlocal"):
            extract(data, src, self.out)
        self.out.mkdir()
        with self.assertRaisesRegex(ReelError, "already exists"):
            extract(data, src, self.out)

    def test_whole_map_rotation_repetition_and_explicit_zero(self):
        (self.root / "a").write_bytes(b"01234567")
        a = '#EXT-X-MAP:URI="a",BYTERANGE="1@0"'
        b = '#EXT-X-MAP:URI="a",BYTERANGE="2@1"'
        (self.root / "all.ts").write_bytes(b"WHOLE")
        body = "\n".join([a, segment("a", "2@3"), b, segment("all.ts"), a, segment("a", "3@0")])
        data = playlist(body)
        result = extract(data, self.root, self.out)
        self.assertEqual([(self.out / f["file"]).read_bytes() for f in result["files"]],
                         [b"0", b"34", b"12", b"WHOLE", b"012"])
        self.assertEqual([s["map"] for s in result["segments"]], ["init-0000", "init-0001", "init-0000"])

    @unittest.skipUnless(shutil.which("ffmpeg"), "optional independent FFmpeg decoder unavailable")
    def test_encoder_fmp4_and_reconstructed_playlist_decode_same_frames(self):
        extract(parse((DEMO / "rundown.m3u8").read_text()), DEMO, self.out)
        def frame_hashes(path):
            proc = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-an", "-f", "framemd5", "-"],
                                  capture_output=True, text=True, check=True)
            return [line.rsplit(",", 1)[-1] for line in proc.stdout.splitlines() if line.startswith("0,")]
        expected = frame_hashes(DEMO / "reel.mp4")
        self.assertEqual(len(expected), 24)
        self.assertEqual(frame_hashes(self.out / "index.m3u8"), expected)

    def test_verify_compares_source_even_after_ledger_is_rewritten(self):
        (self.root / "one.ts").write_bytes(b"ABCD")
        data = playlist(segment("one.ts"))
        result = extract(data, self.root, self.out)
        self.assertEqual(verify(data, self.root, self.out), 1)
        changed = b"ABCE"
        (self.out / result["files"][0]["file"]).write_bytes(changed)
        result["files"][0]["sha256"] = hashlib.sha256(changed).hexdigest()
        (self.out / "plan.json").write_text(json.dumps(result))
        with self.assertRaisesRegex(ReelError, "differs from source"):
            verify(data, self.root, self.out)

    def test_verification_checks_manifest_and_ledger(self):
        data = select_window(parse((DEMO / "rundown.m3u8").read_text()), "71:72")
        result = extract(data, DEMO, self.out)
        self.assertEqual(verify(data, DEMO, self.out), 3)
        ledger = self.out / "plan.json"
        ledger.write_text("{}")
        with self.assertRaisesRegex(ReelError, "source ledger"):
            verify(data, DEMO, self.out)
        ledger.write_text(json.dumps(result))
        index = self.out / "index.m3u8"
        index.write_text(index.read_text().replace("DISCONTINUITY-SEQUENCE:5", "DISCONTINUITY-SEQUENCE:4"))
        with self.assertRaisesRegex(ReelError, "metadata"):
            verify(data, DEMO, self.out)

    @unittest.skipUnless(shutil.which("ffmpeg"), "optional independent FFmpeg decoder unavailable")
    def test_incident_window_decodes_exact_last_eight_source_frames(self):
        data = select_window(parse((DEMO / "rundown.m3u8").read_text()), "72")
        extract(data, DEMO, self.out)
        def decode(path):
            return subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo",
                                            "-pix_fmt", "yuv420p", "-"])
        original = decode(DEMO / "reel.mp4")
        incident = decode(self.out / "index.m3u8")
        self.assertEqual(len(incident), 128 * 72 * 3 // 2 * 8)
        self.assertEqual(incident, original[-len(incident):])

    def test_cli_exit_and_context(self):
        source = self.root / "broken.m3u8"
        source.write_text("#EXTM3U\n#EXTINF:1,\n#EXT-X-BYTERANGE:7\nlocal.ts\n#EXT-X-ENDLIST")
        proc = subprocess.run([sys.executable, str(ROOT / "range_reel.py"), "plan", str(source)],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("line 4", proc.stderr)
        self.assertFalse(proc.stdout)


if __name__ == "__main__":
    unittest.main()
