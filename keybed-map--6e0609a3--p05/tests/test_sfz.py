from pathlib import Path
import tempfile
import unittest

from sfzmap import MapError, evaluate, note, parse


class Sfz(unittest.TestCase):
    def read(self, text):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
            p = Path(d, "test.sfz")
            p.write_text(text, encoding="utf-8")
            return parse(p)

    ctx = dict(event="attack", rand=None, strike=None, cc={}, phrase=None)

    def test_inheritance_reset_and_key_order(self):
        regs = self.read("<global> key=C4\n<master> hikey=68\n<group> lokey=61\n"
                         "<region>sample=two words.wav\n<group><region>sample=b\n"
                         "<region>key=64 lokey=63 sample=c\n<master><region>sample=d")
        self.assertEqual([r.keys for r in regs], [(61,68),(60,68),(63,64),(60,60)])
        self.assertEqual(regs[1].ops["lokey"].line, 1)
        self.assertEqual(regs[0].ops["sample"].value, "two words.wav")
        self.assertEqual(self.read("<region> lokey=30 key=50 sample=x")[0].keys, (50,50))

    def test_conditions(self):
        r = self.read("<group> locc64=64 lorand=.5 seq_length=2\n"
                      "<region> seq_position=2 sample=x mystery=42 trigger=legato")[0]
        self.assertEqual(len(evaluate(r, self.ctx)), 5)
        ctx = dict(self.ctx, cc={64:64}, rand=.5, strike=4, phrase="legato")
        self.assertEqual(evaluate(r, ctx), ["mystery=42"])
        for changes in [dict(cc={64:63}), dict(rand=.499), dict(strike=3), dict(phrase="first"), dict(event="release")]:
            self.assertIsNone(evaluate(r, dict(ctx, **changes)))

    def test_unsupported_trigger_is_possible_in_every_event_class(self):
        r = self.read("<region> sample=x trigger=custom")[0]
        for event in ("attack", "release", "release_key"):
            self.assertEqual(evaluate(r, dict(self.ctx, event=event)), ["trigger=custom"])

    def test_release_separate(self):
        a,b = self.read("<region> sample=a trigger=release <region> sample=b trigger=release_key")
        self.assertIsNone(evaluate(a, self.ctx))
        self.assertEqual(evaluate(b, dict(self.ctx,event="release_key")), [])
        self.assertIsNone(evaluate(b, dict(self.ctx,event="release")))

    def test_reject_invalid(self):
        for text in ["<region>key=fish sample=a", "<region>sample=a lovel=80 hivel=40",
                     "<region>sample=a lorand=nan", "<region>sample=a hirand=0",
                     "<region>sample=a seq_length=2 seq_position=3", "<region>key=60",
                     '<region>sample=$x', '<curve>v000=1', '#include "missing.sfz"',
                     "<control> octave_offset=2 <region>sample=x", "<region> sample="]:
            with self.subTest(text=text), self.assertRaises(MapError):
                self.read(text)

    def test_indexed_gain_has_provenance_without_changing_eligibility(self):
        valid = self.read("<group> amp_velcurve_0=0 <region> sample=x amp_velcurve_127=1")[0]
        self.assertEqual(evaluate(valid, self.ctx), [])
        self.assertEqual(valid.describe()["provenance"]["amp_velcurve_0"]["scope"], "group")
        unknown = self.read("<region> sample=x amp_velcurve_128=1 mystery=1")[0]
        self.assertEqual(set(unknown.unknown), {"amp_velcurve_128", "mystery"})

    def test_nested_includes_inherit_and_return_scope(self):
        with tempfile.TemporaryDirectory() as base:
            root = Path(base)
            (root / "parts").mkdir()
            (root / "map.sfz").write_text('<global> key=61\n#include "parts/group.sfz"\n<region> sample=second')
            (root / "parts/group.sfz").write_text('<group> lovel=90\n#include "region.sfz" // tail')
            (root / "parts/region.sfz").write_text('<region> sample=first')
            first, second = parse(root / "map.sfz")
            self.assertEqual(first.velocities, (90, 127))
            self.assertEqual(second.velocities, first.velocities)
            self.assertEqual(second.keys, (61, 61))
            self.assertEqual(Path(first.file), root / "parts/region.sfz")
            self.assertEqual(Path(second.ops["lovel"].file), root / "parts/group.sfz")
            (root / "parts/region.sfz").write_text('#include "../map.sfz"')
            with self.assertRaisesRegex(MapError, "循环引用"):
                parse(root / "map.sfz")

    def test_pitch_bounds(self):
        self.assertEqual([note(x) for x in ["C-1","Db4","C#4","G9"]], [0,61,61,127])
        with self.assertRaises(ValueError):
            note("G#9")
