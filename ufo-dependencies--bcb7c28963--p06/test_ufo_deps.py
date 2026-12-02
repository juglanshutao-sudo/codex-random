import contextlib
import io
import json
from pathlib import Path
import plistlib
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from fontTools.pens.recordingPen import RecordingPointPen
from fontTools.ufoLib import UFOReader

from demo import create, glyph, plist
from ufo_deps import main


class HandOff(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source.ufo"
        create(self.source)
        self.out = self.root / "handoff.ufo"
        self.default = self.source / "glyphs"
        self.mapping = plistlib.loads((self.default / "contents.plist").read_bytes())

    def cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main([str(arg) for arg in args])
        return code, json.loads(out.getvalue()) if out.getvalue() else {}, err.getvalue()

    def test_layer_selection_with_custom_default_name(self):
        code, result, _ = self.cli("layers", self.source)
        self.assertEqual(code, 0)
        self.assertEqual(result["layers"], {"Ink": "glyphs", "Pencil": "glyphs.pencil"})
        self.assertEqual(self.cli("trace", self.source, "badge")[1]["layer"], "Ink")
        self.assertEqual(self.cli("trace", self.source, "A", "--layer", "unknown")[0], 2)

    def test_diamond_and_repeated_occurrences_with_transforms(self):
        code, r, _ = self.cli("trace", self.source, "badge", "Agrave", "badge")
        self.assertEqual(code, 0)
        self.assertEqual(r["roots"], ["Agrave", "badge"])
        self.assertEqual(set(r["glyphs"]), {"A", "tick", "Aacute", "Agrave", "badge"})
        self.assertEqual(r["component_occurrences"], 7)
        self.assertEqual(r["glyphs"]["Aacute"]["incoming_occurrences"], 2)
        self.assertEqual(r["glyphs"]["tick"]["incoming_occurrences"], 2)
        self.assertEqual(r["glyphs"]["badge"]["components"][-1]["transform"], [1, 0, 0, 1, 1280, 0])
        self.assertEqual(r["glyphs"]["Agrave"]["components"][-1]["transform"], [-1, 0, 0, 1, 352, 705])

    def test_reopened_package_with_editable_components_and_png(self):
        code, result, err = self.cli("pack", self.source, "badge", "--output", self.out)
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(result["verified"]["reopened_glyphs"], 5)
        with UFOReader(self.out, validate=True) as reader:
            self.assertEqual(reader.getLayerNames(), ["public.default"])
            glyphs = reader.getGlyphSet()
            info = SimpleNamespace()
            reader.readInfo(info)
            self.assertEqual(info.unitsPerEm, 1000)
            self.assertEqual(set(glyphs.keys()), {"A", "tick", "Aacute", "Agrave", "badge"})
            self.assertEqual(glyphs.getComponentReferences(["badge"])["badge"], ["Aacute", "Agrave", "Aacute"])
            pen = RecordingPointPen()
            glyphs.readGlyph("A", SimpleNamespace(), pointPen=pen)
            self.assertEqual(sum(op == "beginPath" for op, *_ in pen.value), 2)
            for name in glyphs.keys():
                self.assertEqual(glyphs.getGLIF(name), (self.default / self.mapping[name]).read_bytes())
            self.assertEqual(reader.readImage("registration.png"), (self.source / "images/registration.png").read_bytes())
        self.assertFalse((self.out / "features.fea").exists())
        self.assertEqual(self.cli("trace", self.out, "badge")[1]["glyphs"], result["glyphs"])

    def test_nondefault_success_and_isolated_failures(self):
        code, report, _ = self.cli("pack", self.source, "A", "--layer", "Pencil", "--output", self.out)
        self.assertEqual(code, 0)
        self.assertEqual(set(report["glyphs"]), {"A"})
        self.assertFalse((self.out / "images").exists())
        code, report, _ = self.cli("trace", self.source, "badge", "loopA", "--layer", "Pencil")
        self.assertEqual(code, 1)
        self.assertIn({"kind": "missing-glyph", "path": ["badge", "Aacute", "tick"]}, report["issues"])
        self.assertIn({"kind": "cycle", "path": ["loopA", "loopB", "loopA"],
                       "cycle": ["loopA", "loopB", "loopA"]}, report["issues"])

    def test_faults_leave_output_untouched(self):
        dest = self.root / "never.ufo"
        code, _, _ = self.cli("pack", self.source, "not-here", "--output", dest)
        self.assertEqual(code, 1)
        self.assertFalse(dest.exists())
        dest.mkdir()
        (dest / "notes.txt").write_text("conserve")
        self.assertEqual(self.cli("pack", self.source, "A", "--output", dest)[0], 2)
        self.assertEqual((dest / "notes.txt").read_text(), "conserve")
        self.assertEqual(self.cli("pack", self.source, "A", "--output", self.source / "extra.ufo")[0], 2)
        self.assertFalse((self.source / "extra.ufo").exists())

    def test_broken_glif_only_affects_selected_closure(self):
        (self.default / self.mapping["spare"]).write_text("<glyph>")
        self.assertEqual(self.cli("trace", self.source, "A")[0], 0)
        code, r, _ = self.cli("pack", self.source, "spare", "--output", self.out)
        self.assertEqual((code, r["issues"][0]["kind"]), (1, "unreadable-glif"))
        self.assertFalse(self.out.exists())

    def test_missing_image(self):
        (self.source / "images/registration.png").unlink()
        code, r, _ = self.cli("pack", self.source, "badge", "--output", self.out)
        self.assertEqual(code, 1)
        self.assertEqual(r["issues"][0]["path"], ["badge", "Aacute", "tick"])
        self.assertFalse(self.out.exists())

    def test_png_crc_blocks_incomplete_handoff(self):
        image = self.source / "images/registration.png"
        content = bytearray(image.read_bytes())
        content[content.index(b"IDAT") + 4] ^= 4
        image.write_bytes(content)
        code, result, _ = self.cli("pack", self.source, "tick", "--output", self.out)
        self.assertEqual(code, 1)
        self.assertIn("checksum", result["issues"][0]["detail"])
        self.assertFalse(self.out.exists())

    def test_nonfinite_affine_transform_is_localized(self):
        (self.default / self.mapping["spare"]).write_bytes(glyph("spare", components=[("A", {"xScale": "nan"})]))
        code, result, _ = self.cli("pack", self.source, "spare", "--output", self.out)
        self.assertEqual((code, result["issues"][0]["kind"]), (1, "unreadable-glif"))
        self.assertFalse(self.out.exists())

    def test_invalid_fontinfo_fails_before_publication(self):
        (self.source / "fontinfo.plist").write_text("broken")
        self.assertEqual(self.cli("pack", self.source, "A", "--output", self.out)[0], 2)
        self.assertFalse(self.out.exists())
        self.assertFalse(any(self.root.glob(".ufo-deps-*")))

    def test_escaped_filename_refused(self):
        self.mapping["escape"] = "../stolen.glif"
        plist(self.default / "contents.plist", self.mapping)
        self.assertEqual(self.cli("trace", self.source, "escape")[0], 2)

    def test_symbolic_link_outside_source_refused(self):
        file = self.default / self.mapping["A"]
        outside = self.root / "outside.glif"
        file.rename(outside)
        file.symlink_to(outside)
        code, report, _ = self.cli("pack", self.source, "A", "--output", self.out)
        self.assertEqual(code, 1)
        self.assertIn("outside", report["issues"][0]["detail"])
        self.assertFalse(self.out.exists())

    def test_repeatable_certificate(self):
        _, report, _ = self.cli("trace", self.source, "badge")
        self.assertEqual(report, self.cli("trace", self.source, "badge")[1])
        expected = Path(__file__).with_name("evidence") / "demo-trace.json"
        self.assertEqual(report, json.loads(expected.read_text()))

    def test_deep_dependency_chain(self):
        depth = 1100
        for idx in range(depth):
            name = f"g{idx}"
            filename = name + ".glif"
            ref = [(f"g{idx + 1}", {})] if idx + 1 < depth else []
            (self.default / filename).write_bytes(glyph(name, components=ref))
            self.mapping[name] = filename
        plist(self.default / "contents.plist", self.mapping)
        code, report, _ = self.cli("trace", self.source, "g0")
        self.assertEqual((code, report["glyph_count"]), (0, depth))


if __name__ == "__main__":
    unittest.main(verbosity=2)
