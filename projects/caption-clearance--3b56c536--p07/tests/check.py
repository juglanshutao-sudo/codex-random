"""Offline contract checks including a separate exhaustive-assignment oracle."""
import itertools
import json
import random
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from clearance import plan, parse

EMPTY = {"regions": []}


def example(name, track=None):
    return ((ROOT / f"examples/{name}.vtt").read_text(),
            json.loads((ROOT / f"examples/{track or name}.json").read_text()))


class Check(unittest.TestCase):
    def test_studio(self):
        source, regions = example("studio")
        output, report = plan(source, regions)
        poses = [c["pose"] for c in report["cues"]]
        self.assertEqual(poses, ["upper", "lower", None, "locked", "lower", "lower"])
        self.assertEqual(report["review_count"], 1)
        self.assertIn("8000", str(report["cues"][2]["candidates"]))
        _, before, _ = parse(source)
        _, after, _ = parse(output)
        for a, b in zip(before, after, strict=True):
            self.assertEqual((a.identifier, a.start, a.end, a.payload), (b.identifier, b.start, b.end, b.payload))
        self.assertEqual(before[3].settings, after[3].settings)
        self.assertEqual(after[4].settings.count("align:center"), 1)

    def test_crossing(self):
        source, regions = example("crossing")
        output, report = plan(source, regions)
        self.assertEqual(source, output)
        candidates = report["cues"][0]["candidates"]
        self.assertEqual([(c["conflicts"][0]["start_ms"], c["conflicts"][0]["end_ms"])
                          for c in candidates], [(3000, 4000), (4000, 5000)])

    def test_crowd(self):
        source, data = example("crowd", "empty-regions")
        output, report = plan(source, data)
        self.assertEqual(source, output)
        self.assertEqual(report["review_count"], 3)
        self.assertEqual(len(report["joint_conflicts"]), 3)
        self.assertEqual(report["joint_conflicts"][-1]["cue_numbers"], [2, 3])
        self.assertEqual(report["joint_conflicts"][-1]["end_ms"], 3000)

    def test_preserve(self):
        source = "\ufeffWEBVTT title\r\n\r\nNOTE article\r\nline\r\n\r\ncue one\r\n00:00.000\t-->  00:04.000\r\n<v A>“Hello”</v>"
        output, report = plan(source, EMPTY)
        self.assertEqual(output.replace(" line:-1 position:50%,center size:100% align:center", ""), source)
        self.assertEqual(report["review_count"], 0)
        self.assertEqual(plan(output, EMPTY)[0], output)

    def test_unsupported(self):
        for change in [" vertical:rl", " region:a", " line:-3", " position:0%,line-left", " align:end", " align:center align:start"]:
            src = f"WEBVTT\n\n00:00.000 --> 00:04.000{change}\nHello"
            self.assertEqual(plan(src, EMPTY)[1]["review_count"], 1)
            self.assertEqual(plan(src, EMPTY)[0], src)
        styled = "WEBVTT\n\nSTYLE\n::cue {font-size:100px}\n\n00:00.000 --> 00:04.000\nx"
        self.assertEqual(plan(styled, EMPTY)[1]["review_count"], 1)

    def test_edges_and_lock(self):
        source = "WEBVTT\n\n00:00.000 --> 00:04.000 vertical:rl\none\n\n00:00.000 --> 00:03.000\ntwo"
        output, report = plan(source, {"regions": [], "cue_overrides": {"1": {"locked_rect": [0,.2,.2,.6]}}})
        self.assertIn("vertical:rl", output)
        self.assertEqual([x["status"] for x in report["cues"]], ["locked", "placed"])
        touching = {"regions": [{"start_ms":0,"end_ms":4000,"label":"touch","rect":[0,.86,1,.93]}]}
        cue = "WEBVTT\n\n00:00.000 --> 00:04.000\nx"
        self.assertEqual(plan(cue, touching)[1]["cues"][0]["pose"], "lower")

    def test_invalid(self):
        cue = "WEBVTT\n\n00:00.000 --> 00:04.000\nx"
        for data in [{}, {"regions": [None]}, {"regions": [], "cue_overrides": {"2": {"rows":1}}},
                     {"regions":[{"label":"x","start_ms":0,"end_ms":0,"rect":[0,0,1,1]}]}]:
            with self.assertRaises(ValueError):
                plan(cue, data)
        with self.assertRaises(ValueError):
            plan("WEBVTT\n\nid\n00:00,00 --> 00:01,00\nx", EMPTY)

    def test_oracle(self):
        # Exhaustive independent schedule objective for randomized nonoverlapping cues.
        rng = random.Random(804)
        for _ in range(60):
            n = rng.randrange(1, 9)
            allowed = [rng.choice([{"lower", "upper"}, {"lower"}, {"upper"}]) for i in range(n)]
            src = "WEBVTT\n\n" + "\n\n".join(
                f"00:{i:02d}.000 --> 00:{i+1:02d}.000\nx" for i in range(n))
            regions = []
            for i, choices in enumerate(allowed):
                if len(choices) == 1:
                    rect = [0,0,1,.3] if "lower" in choices else [0,.67,1,1]
                    regions.append({"label":"band","start_ms":i*1000,"end_ms":(i+1)*1000,"rect":rect})
            oracle = min(sum(p=="upper" for p in path) + 2*sum(a!=b for a,b in zip(path, path[1:]))
                         for path in itertools.product(*allowed))
            self.assertEqual(plan(src, {"regions": regions})[1]["cost"], oracle)

    def test_cli(self):
        with tempfile.TemporaryDirectory(prefix="clearance-check-") as tmp:
            out = Path(tmp) / "out"
            args = [sys.executable, str(ROOT/"clearance.py"), str(ROOT/"examples/studio.vtt"),
                    str(ROOT/"examples/studio.json"), "--out", str(out), "--fail-on-review"]
            self.assertEqual(subprocess.run(args, capture_output=True).returncode, 3)
            for name in ("captions.vtt", "report.json", "preview.txt"):
                self.assertEqual((out/name).read_bytes(), (ROOT/"examples/planned"/name).read_bytes())
            self.assertEqual(subprocess.run(args, capture_output=True).returncode, 2)

    def test_saved_native_evidence(self):
        native = ROOT / "evidence/studio"
        observed = json.loads((native / "measurements.json").read_text())
        self.assertEqual([len(s["active_ids"]) for s in observed["results"]], [1,1,1,2,1])
        for s in observed["results"]:
            png = (native / s["screenshot"]).read_bytes()
            self.assertEqual(png[:8], bytes.fromhex("89504e470d0a1a0a"))
            self.assertEqual(struct.unpack(">II", png[16:24]), (640, 360))
            for record in s["checks"]:
                if record["cue"] == "hold":
                    self.assertEqual(record["paint_intersects"], ["Full-frame lesson slide"])
                else:
                    self.assertEqual(record["paint_intersects"], [])
                    p, r = record["observed_paint_px"], record["predicted_envelope_px"]
                    self.assertTrue(r[0] <= p[0] < p[2] <= r[2] and r[1] <= p[1] < p[3] <= r[3])

    def test_complete_wrapping(self):
        src, marks = example("wrapping")
        upper, report = plan(src, marks)
        self.assertEqual([c["pose"] for c in report["cues"]], ["upper", "upper"])
        self.assertEqual(upper.count("line:1 position:50%,center size:100%"), 2)
        self.assertEqual(plan(src, EMPTY)[0].count("line:-1 position:50%,center size:100%"), 2)
        for x in json.loads((ROOT/"evidence/wrapping/comparison.json").read_text())["records"]:
            self.assertNotEqual(x["v1"]["rgb_sha256"], x["source"]["rgb_sha256"])
            self.assertEqual(x["current"]["rgb_sha256"], x["source"]["rgb_sha256"])
            self.assertEqual(x["current-lower"]["rgb_sha256"], x["source"]["rgb_sha256"])

    def test_lock_uncertainty(self):
        src = "WEBVTT\n\nx\n00:00.000 --> 00:01.000 line:78% size:80%\n" + ("watch " * 16)
        output, report = plan(src, EMPTY)
        self.assertEqual(output, src)
        self.assertIn("percentage line may clip", report["cues"][0]["reason"])
        src = src.replace(" line:78% size:80%", "").replace("watch " * 16, "W" * 90)
        self.assertIn("unbroken token", plan(src, EMPTY)[1]["cues"][0]["reason"])

    def test_calibrated_margin_and_fail_closed(self):
        source = (ROOT/"evidence/v0/input.vtt").read_text()
        marks = json.loads((ROOT/"examples/margin.json").read_text())
        profile = json.loads((ROOT/"examples/measured-margin/native-profile.json").read_text())
        self.assertEqual(plan(source, marks)[1]["review_count"], 1)
        output, report = plan(source, marks, profile)
        self.assertEqual(output, source)
        self.assertEqual(report["review_count"], 0)
        selected = report["cues"][1]["candidates"][0]
        self.assertGreater(selected["rect"][0], .4)
        self.assertLess(selected["layout_rect"][0], .1)
        profile["cues"]["2"]["locked"]["complete"] = False
        self.assertEqual(plan(source, EMPTY, profile)[1]["review_count"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
