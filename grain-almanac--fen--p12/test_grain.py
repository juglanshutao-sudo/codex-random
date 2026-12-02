import copy
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
import wave

import grain


ROOT = Path(__file__).parent


class RenderChecks(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.source = ROOT / "samples/ruler.wav"
        self.score = grain.load_json(ROOT / "samples/rain-ruler.json")
        self.score["sections"] = [dict(self.score["sections"][0], seconds=0.1, density=80,
                                       grain_ms=22, fade_ms=[5, 10])]

    def test_clipped_scan_uses_reflection(self):
        self.assertEqual([grain.read_at([0, 2, 4], x) for x in (-.5, 0, 1.5, 2, 2.5, 4)], [1, 0, 3, 4, 3, 0])
        self.assertEqual(grain.read_at([3], 700.1), 3)

    def test_extreme_panning_and_smooth_section_ends(self):
        self.score["sections"][0].update(pan=[1, 1], spread=0)
        result = grain.make_bundle(self.source, self.score, 1, self.base / "hard")
        with wave.open(str(self.base / "hard/mix.wav")) as wav:
            samples = list(struct.iter_unpack("<hh", wav.readframes(wav.getnframes())))
        self.assertTrue(all(l == 0 for l, r in samples))
        self.assertGreater(max(abs(r) for l, r in samples), 100)
        self.assertEqual(samples[0], (0, 0))
        self.assertEqual(samples[-1], (0, 0))
        self.assertEqual(result["sections"][0]["frames"], 2205)

    def test_recipe_and_variation(self):
        first = grain.make_bundle(self.source, self.score, 91, self.base / "one")
        twin = grain.make_bundle(self.source, first["score"], first["seed"], self.base / "two", first)
        self.assertEqual(first, twin)
        alt = grain.make_bundle(self.source, self.score, 92, self.base / "other")
        self.assertNotEqual(first["wav_sha256"], alt["wav_sha256"])
        broken = dict(first, wav_sha256="0"*64)
        with self.assertRaisesRegex(ValueError, "differs"):
            grain.make_bundle(self.source, self.score, 91, self.base / "bad", broken)
        self.assertFalse((self.base / "bad").exists())

    def test_recipe_audit_fields_are_verified(self):
        original = grain.make_bundle(self.source, self.score, 71, self.base / "original")
        mutations = (
            ("sample_rate", lambda r: r.update(sample_rate=777777)),
            ("sections[0].rms_pcm[0]", lambda r: r["sections"][0].update(rms_pcm=[111, 222])),
            ("sections[0].grains", lambda r: r["sections"][0].pop("grains")),
            ("surplus", lambda r: r.update(surplus=True)),
        )
        for field, mutate in mutations:
            with self.subTest(field=field):
                changed = copy.deepcopy(original)
                mutate(changed)
                with self.assertRaises(ValueError) as error:
                    grain.make_bundle(self.source, self.score, 71, self.base / "tampered", changed)
                self.assertIn(field, str(error.exception))
                self.assertFalse((self.base / "tampered").exists())

    def test_bad_score_preserves_existing_output(self):
        invalid = copy.deepcopy(self.score)
        invalid["sections"][0]["scan"] = [0, float("nan")]
        with self.assertRaisesRegex(ValueError, "scan"):
            grain.make_bundle(self.source, invalid, 1, self.base / "invalid")
        self.assertFalse((self.base / "invalid").exists())
        with self.assertRaisesRegex(ValueError, "new output"):
            grain.make_bundle(self.source, self.score, 1, self.base)

    def test_antiphase_routing(self):
        path = self.base / "antiphase.wav"
        frames = [(3000 if i % 16 < 8 else -3000) for i in range(8000)]
        with wave.open(str(path), "wb") as wav:
            wav.setparams((2, 2, 8000, 0, "NONE", "not compressed"))
            wav.writeframes(b"".join(struct.pack("<hh", x, -x) for x in frames))
        for mode in ("auto", "left", "right", "mid", "side"):
            self.score["source_channel"] = mode
            rec = grain.make_bundle(path, self.score, 37, self.base / mode)
            self.assertEqual(rec["channel_used"], "left" if mode == "auto" else mode)
            self.assertEqual(rec["sections"][0]["peak_pcm"] == 0, mode == "mid")
        for mode in ("left", "side"):
            self.assertEqual((self.base / mode / "mix.wav").read_bytes(),
                             (self.base / "auto/mix.wav").read_bytes())
        self.score["source_channel"] = "side"
        with self.assertRaisesRegex(ValueError, "stereo"):
            grain.make_bundle(self.source, self.score, 37, self.base / "mono-side")

    def test_routing_threshold_and_right_selection(self):
        path = self.base / "probes.wav"
        for a, b, expected in [(12, -16, "right"), (8, -16, "mid"), (1, 1, "mid"), (0, 0, "mid")]:
            with wave.open(str(path), "wb") as wav:
                wav.setparams((2, 2, 8000, 0, "NONE", "not compressed"))
                wav.writeframes(struct.pack("<hh", a, b))
            self.assertEqual(grain.read_source(path, "auto")[3], expected)

    def test_pcm_widths_stereo_and_truncation(self):
        for width in (1, 2, 3, 4):
            path = self.base / f"w{width}.wav"
            half = 2 ** (8*width-2)
            pair = bytes([128, 192]) if width == 1 else bytes(width) + half.to_bytes(width, "little", signed=True)
            with wave.open(str(path), "wb") as out:
                out.setparams((2, width, 8000, 1, "NONE", "not compressed"))
                out.writeframes(pair)
            sig, _, _, _ = grain.read_source(path)
            self.assertEqual(list(sig), [.25])
        path.write_bytes(path.read_bytes()[:-1])
        with self.assertRaisesRegex(ValueError, "truncated"):
            grain.read_source(path)


if __name__ == "__main__":
    unittest.main()
