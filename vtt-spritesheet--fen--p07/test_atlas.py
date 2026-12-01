import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from atlas_audit import audit

HERE = Path(__file__).resolve().parent
DEMO = HERE / "examples"
IMG = "atlases/Field%20Notes.jpg"


class StoryboardTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name) / "release"
        shutil.copytree(DEMO, self.base)
        self.track = self.base / "draft.vtt"

    def sequence(self, cues, **opts):
        self.track.write_text("WEBVTT\n\n" + "\n\n".join(
            f"{s} --> {e}\n{ref}" for s, e, ref in cues))
        return audit(self.track, **opts)

    def test_normal_cli_and_export(self):
        for name, code in [("ready", 0), ("damaged", 1)]:
            proc = subprocess.run([sys.executable, HERE / "atlas_audit.py", self.base / (name+".vtt"),
                                   "--format", "json"], capture_output=True)
            self.assertEqual(proc.returncode, code, proc.stderr)
            obj = json.loads(proc.stdout)
            self.assertEqual(len(obj["cues"]), 4)
            self.assertEqual({i["code"] for i in obj["issues"]},
                             {"crop-bounds", "missing", "gap", "overlap"} if code else set())
            self.assertEqual(obj["cues"][0]["size"], [240, 120])

    def test_paths(self):
        target = self.base / "sub"
        target.mkdir()
        self.track = target / "track.vtt"
        (self.base / "outside").symlink_to(self.base.parent, target_is_directory=True)
        files = ["../"+IMG+"?cache=2", "/"+IMG, "../../outside.jpg", "/outside/else.jpg",
                 "https://cdn.example/sample.jpg", "../atlas%2/shot.jpg", "a%00.jpg"]
        times = [f"00:0{i}.000" for i in range(len(files)+1)]
        obj = self.sequence(list(zip(times, times[1:], files)), root=self.base)
        self.assertEqual([i["code"] for i in obj["issues"]],
                         ["outside-root", "outside-root", "external", "path", "path"])
        self.assertTrue(all(c["crop"] == (0, 0, 240, 120) for c in obj["cues"][:2]))

    def test_time_window_and_nesting(self):
        cues = [("00:10.000","00:20.000", IMG), ("00:12.000","00:13.000",IMG),
                ("00:15.000","00:16.000",IMG), ("00:21.000","00:22.000",IMG)]
        obj = self.sequence(cues, start=10000, end=24000)
        self.assertEqual([(i["code"], i["start_ms"], i["end_ms"]) for i in obj["issues"]],
                         [("overlap",12000,13000), ("overlap",15000,16000),
                          ("gap",20000,21000), ("gap",22000,24000)])

    def test_malformed_then_valid(self):
        cues = [("00:60.000","00:61.000", IMG), ("00:02.000","00:01.000",IMG),
                ("00:00.000","00:01.000",IMG+"#xywh=1,1,0,2"),
                ("00:01.000","00:02.000",IMG+"#xywh=-1,1,2,2"),
                ("00:02.000","00:03.000",IMG)]
        obj = self.sequence(cues)
        self.assertEqual([i["code"] for i in obj["issues"]], ["timing","timing","crop-empty","fragment"])
        self.assertTrue(obj["cues"][-1]["verified"])

    def test_signature_bom_and_non_image(self):
        (self.base / "bad.png").write_bytes(b"not an image")
        self.track.write_bytes(b"\xef\xbb\xbfWEBVTT\r\n\r\n00:00.000 --> 00:01.000\r\nbad.png")
        self.assertEqual(audit(self.track)["issues"][0]["code"], "image")
        self.track.write_text("WEBVTTit\n")
        self.assertEqual(audit(self.track)["issues"][0]["code"], "header")


if __name__ == "__main__":
    unittest.main()
