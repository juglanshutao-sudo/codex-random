import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

from project import compile_scene, pose_at
from score import ScoreError, load_score, parse_score
from svg import render_loop, render_sheet


ROOT = Path(__file__).resolve().parents[1]
NS = {"s": "http://www.w3.org/2000/svg"}


def source():
    return {
        "version": 1,
        "title": "A & B <Paper>",
        "duration": 4,
        "fps": 10,
        "screen": {"width": 320, "height": 180, "z": 10},
        "lamp": [{"t": 0, "position": [0, 0, 0]}, {"t": 2, "position": [3, -2, 0]}],
        "occluders": [
            {"id": "square", "points": [[-1, -1], [1, -1], [1, 1], [-1, 1]],
             "keys": [{"t": 0, "position": [0, 0, 5]},
                      {"t": 2, "position": [0, 0, 5]}]},
            {"id": "deep", "points": [[-1, -1], [1, -1], [0, 1]],
             "keys": [{"t": 0, "position": [0, 0, 8]}]},
        ],
        "frames": [0, 1.125, 2, 3.4, 4],
    }


class ProjectionTests(unittest.TestCase):
    def test_displaced_lamp_reverses_shadow_and_preserves_width(self):
        scene = compile_scene(parse_score(source()))
        early, later = (pose_at(scene.score, scene.score.occluders[0], t) for t in (0, 2))
        self.assertEqual((early.x, early.y, early.scale), (0, 0, 2))
        self.assertEqual((later.x, later.y, later.scale), (-3, 2, 2))
        deeper = pose_at(scene.score, scene.score.occluders[1], 2)
        self.assertEqual((deeper.x, deeper.y, deeper.scale), (-0.75, 0.5, 1.25))

    def test_depth_by_itself_changes_projection(self):
        data = source()
        data["occluders"][0]["keys"][1]["position"][2] = 2
        scene = compile_scene(parse_score(data))
        later = pose_at(scene.score, scene.score.occluders[0], 2)
        self.assertEqual((later.x, later.y, later.scale), (-12, 8, 5))

    def test_wrong_plane_between_unsynchronized_keys_is_rejected(self):
        data = source()
        data["lamp"][1]["position"][2] = 7
        data["occluders"][0]["keys"] = [
            {"t": 0, "position": [0, 0, 6]},
            {"t": 3, "position": [0, 0, 6]},
        ]
        with self.assertRaisesRegex(ScoreError, "square.*2.*plane order"):
            compile_scene(parse_score(data))

    def test_positive_but_unsafe_plane_gap_is_rejected(self):
        data = source()
        data["occluders"][0]["keys"][1]["position"][2] = 0.05
        with self.assertRaisesRegex(ScoreError, "square.*magnification"):
            compile_scene(parse_score(data))

    def test_angles_use_shortest_arc(self):
        data = source()
        data["occluders"][0]["keys"][0]["angle"] = 350
        data["occluders"][0]["keys"][1]["angle"] = 10
        scene = compile_scene(parse_score(data))
        occluder = scene.score.occluders[0]
        self.assertEqual([pose_at(scene.score, occluder, t).angle for t in (0, 1, 2, 3, 4)],
                         [350, 360, 370, 360, 350])

    def test_sampler_includes_still_and_authored_times(self):
        data = source()
        data["lamp"][1]["t"] = 2.125
        scene = compile_scene(parse_score(data))
        self.assertTrue({0, 1.125, 2.125, 3.4, 4}.issubset(scene.times))
        self.assertLessEqual(max(b - a for a, b in zip(scene.times, scene.times[1:])), 0.10000000001)


class InputTests(unittest.TestCase):
    def test_nonfinite_and_boolean_coordinates_fail_at_the_field(self):
        for value in (float("nan"), float("inf"), True):
            with self.subTest(value=value):
                data = source()
                data["lamp"][0]["position"][1] = value
                with self.assertRaisesRegex(ScoreError, r"lamp\[0\].position\[1\]"):
                    parse_score(data)

    def test_seam_and_order_constraints_identify_track(self):
        for bad_keys in ([1, 2], [0, 0], [0, 4]):
            with self.subTest(times=bad_keys):
                data = source()
                for key, t in zip(data["lamp"], bad_keys):
                    key["t"] = t
                with self.assertRaisesRegex(ScoreError, r"lamp\["):
                    parse_score(data)

    def test_duplicate_json_keys_fail_in_loader(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "score.json"
            file.write_text('{"duration": 4, "duration": 5}', encoding="utf-8")
            with self.assertRaisesRegex(ScoreError, "duplicate.*duration"):
                load_score(file)

    def test_oversized_json_integer_uses_author_facing_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "score.json"
            file.write_text('{"duration": ' + "1" * 5000 + "}", encoding="utf-8")
            run = subprocess.run([sys.executable, str(ROOT / "umbra.py"), "validate", str(file)],
                                 capture_output=True, text=True)
            self.assertEqual(run.returncode, 2)
            self.assertIn("umbra:", run.stderr)

    def test_blank_degenerate_invalid_svg_and_unknown_values_fail(self):
        for field, value in [
            ("title", "  "), ("title", "\u0000paper"), ("title", "\ud800"),
            ("occluders", [{"id": "x", "points": [[0, 0], [1, 1], [2, 2]],
                            "keys": [{"t": 0, "position": [1, 1, 2]}]}]),
            ("unknown", 1),
        ]:
            with self.subTest(field=field, value=str(value)):
                data = source()
                data[field] = value
                with self.assertRaises(ScoreError):
                    parse_score(data)


class OutputTests(unittest.TestCase):
    def test_exports_are_self_contained_and_animate_both_occluders(self):
        scene = compile_scene(parse_score(source()))
        loop = ET.fromstring(render_loop(scene))
        sheet = ET.fromstring(render_sheet(scene))
        self.assertEqual(loop.find("s:title", NS).text, "A & B <Paper>")
        self.assertEqual(len(loop.findall(".//s:animateTransform", NS)), 6)
        self.assertFalse(loop.findall(".//s:script", NS))
        self.assertFalse(sheet.findall(".//s:animateTransform", NS))
        self.assertEqual(len(sheet.findall("./s:svg", NS)), 5)
        for motion in loop.findall(".//s:animateTransform", NS):
            key_times = list(map(float, motion.attrib["keyTimes"].split(";")))
            self.assertEqual(len(key_times), len(motion.attrib["values"].split(";")))
            self.assertEqual([key_times[0], key_times[-1]], [0, 1])
            self.assertTrue(all(a < b for a, b in zip(key_times, key_times[1:])))
            self.assertEqual(motion.attrib["repeatCount"], "indefinite")
            self.assertEqual(motion.attrib["values"].split(";")[0],
                             motion.attrib["values"].split(";")[-1])

    def test_cli_invalid_score_leaves_existing_output_intact(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            score = base / "scene.json"
            output = base / "export"
            output.mkdir()
            loop = output / "loop.svg"
            loop.write_text("previous", encoding="utf-8")
            data = source()
            data["occluders"][0]["keys"][1]["position"][2] = 10
            score.write_text(json.dumps(data), encoding="utf-8")
            run = subprocess.run([sys.executable, str(ROOT / "umbra.py"), "render", str(score),
                                  "--out", str(output)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 2)
            self.assertIn("plane order", run.stderr)
            self.assertEqual(loop.read_text(encoding="utf-8"), "previous")
            self.assertFalse((output / "contact.svg").exists())

    def test_cli_writes_identical_bytes_for_same_score(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            score = base / "scene.json"
            score.write_text(json.dumps(source()), encoding="utf-8")
            outputs = [base / name for name in ("first", "second")]
            for output in outputs:
                run = subprocess.run([sys.executable, str(ROOT / "umbra.py"), "render", str(score),
                                      "--out", str(output)], capture_output=True, text=True)
                self.assertEqual(run.returncode, 0, run.stderr)
            for filename in ("loop.svg", "contact.svg"):
                self.assertEqual((outputs[0] / filename).read_bytes(),
                                 (outputs[1] / filename).read_bytes())


if __name__ == "__main__":
    unittest.main()
