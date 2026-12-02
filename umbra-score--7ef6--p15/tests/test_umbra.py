from bisect import bisect_right
import json
import math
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


def svg_trajectory(scene, name):
    root = ET.fromstring(render_loop(scene))
    node = root.find(f".//s:g[@id='shadow-{name}']", NS)
    tracks = {}
    for motion in node.findall(".//s:animateTransform", NS):
        times = [float(value) * scene.score.duration for value in motion.attrib["keyTimes"].split(";")]
        values = [tuple(map(float, value.split())) for value in motion.attrib["values"].split(";")]
        tracks[motion.attrib["type"]] = times, values

    def interpolate(t):
        sampled = {}
        for kind, (times, values) in tracks.items():
            right = min(len(times) - 1, bisect_right(times, t))
            left = right - 1
            f = (t - times[left]) / (times[right] - times[left])
            sampled[kind] = tuple(a * (1 - f) + b * f for a, b in zip(values[left], values[right]))
        return (*sampled["translate"], sampled["scale"][0], sampled["rotate"][0])

    return interpolate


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


    def test_adaptive_export_controls_the_reviewers_depth_ramp(self):
        score = load_score(ROOT / "examples/depth-stress.json")
        scene = compile_scene(score)
        rendered = svg_trajectory(scene, "square")
        self.assertLess(abs(rendered(0.12)[2] - 64 / 5.5), 0.5 / math.sqrt(2))
        self.assertGreater(len(scene.times), 6)
        self.assertLess(len(scene.times), 80)
        self.assertGreater(scene.base_worst_error.pixels, 42)
        self.assertLessEqual(scene.worst_error.pixels, 0.5)

    def test_adaptive_export_bounds_moving_lamp_rotation_and_scale(self):
        data = source()
        data.update(duration=1, fps=4, frames=[0, 0.29, 0.87], tolerance_px=0.18)
        data["screen"]["z"] = 22
        data["lamp"] = [{"t": 0, "position": [125, 56, -2]},
                        {"t": .3, "position": [71, 116, 1.5]}]
        data["occluders"] = [{"id": "paper", "points": [[-30, -15], [20, -10], [10, 12]],
                               "keys": [{"t": 0, "position": [131, 88, 1.2], "angle": -60, "scale": .36},
                                        {"t": .3, "position": [101, 60, 7.3], "angle": 75, "scale": 1.8}]}]
        scene = compile_scene(parse_score(data))
        rendered = svg_trajectory(scene, "paper")
        peak = 0
        for i in range(1001):
            t = i / 1000
            u = t / .3 if t <= .3 else (1 - t) / .7
            angle = math.radians(135 * u - 60)
            matrix = math.cos(angle), math.sin(angle)
            animated_x, animated_y, animated_scale, animated_angle = rendered(t)
            rendered_angle = math.radians(animated_angle)
            drawn = math.cos(rendered_angle), math.sin(rendered_angle)
            for x, y in data["occluders"][0]["points"]:
                lamp = (125 - 54*u, 56 + 60*u, -2 + 3.5*u)
                vertex = (131 - 30*u + (.36 + 1.44*u) * (matrix[0]*x - matrix[1]*y),
                          88 - 28*u + (.36 + 1.44*u) * (matrix[1]*x + matrix[0]*y),
                          1.2 + 6.1*u)
                ratio = (22 - lamp[2]) / (vertex[2] - lamp[2])
                true_x = lamp[0] + ratio*(vertex[0] - lamp[0])
                true_y = lamp[1] + ratio*(vertex[1] - lamp[1])
                visible_x = animated_x + animated_scale*(drawn[0]*x - drawn[1]*y)
                visible_y = animated_y + animated_scale*(drawn[1]*x + drawn[0]*y)
                peak = max(peak, math.hypot(true_x-visible_x, true_y-visible_y))
        self.assertLessEqual(peak, scene.worst_error.pixels + 1e-6)
        self.assertLessEqual(peak, 0.18)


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

    def test_self_intersections_and_retraces_report_a_polygon_edge(self):
        examples = (
            [[0, 0], [5, 4], [0, 4], [4, 0]],
            [[0, 0], [6, 0], [6, 4], [3, 0], [0, 4]],
            [[0, 0], [5, 0], [2, 0], [4, 4], [0, 4]],
            [[0, 0], [5, 0], [5, 4], [0, 0], [0, 4]],
        )
        for points in examples:
            with self.subTest(points=points):
                data = source()
                data["occluders"][0]["points"] = points
                with self.assertRaisesRegex(ScoreError, r"occluders\[0\]\.points.*(edges|vertex)"):
                    parse_score(data)

    def test_concave_polygon_accepts_collinear_and_explicit_closing_vertex(self):
        data = source()
        data["occluders"][0]["points"] = [[0, 0], [3, 0], [6, 0], [3, 2], [0, 6], [0, 0]]
        item = parse_score(data).occluders[0]
        self.assertEqual(len(item.points), 5)
        self.assertEqual(item.points[3], (3, 2))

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

    def test_fast_depth_diagnostic_identifies_the_object_and_interval(self):
        sample = ROOT / "examples/depth-stress.json"
        run = subprocess.run([sys.executable, str(ROOT / "umbra.py"), "validate", str(sample)],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("square", run.stdout)
        self.assertIn("0–0.24s", run.stdout)
        self.assertIn("0.5 px", run.stdout)
        self.assertEqual(run.stderr, "")

    def test_excessive_adaptive_budget_preserves_existing_pair(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "export"
            output.mkdir()
            loop, still = output / "loop.svg", output / "contact.svg"
            loop.write_bytes(b"old loop")
            still.write_bytes(b"old still")
            score = Path(tmp) / "huge.json"
            data = json.loads((ROOT / "examples/depth-stress.json").read_text(encoding="utf-8"))
            data["tolerance_px"] = 0.01
            data["occluders"][0]["points"] = [[-1e6,-1e6], [1e6,-1e6], [1e6,1e6], [-1e6,1e6]]
            score.write_text(json.dumps(data), encoding="utf-8")
            run = subprocess.run([sys.executable, str(ROOT / "umbra.py"), "render", str(score),
                                  "--out", str(output)], capture_output=True, text=True)
            self.assertEqual(run.returncode, 2)
            self.assertIn("budget", run.stderr)
            self.assertIn("square", run.stderr)
            self.assertEqual(loop.read_bytes(), b"old loop")
            self.assertEqual(still.read_bytes(), b"old still")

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
