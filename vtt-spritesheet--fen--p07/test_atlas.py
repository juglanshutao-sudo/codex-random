from io import BytesIO
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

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

    def test_encoded_fragment_components(self):
        values = [
            "xywh=pixel:120,60,120,60",
            "%78ywh=pixel%3A120%2C60%2C120%2C60",
            "xywh%3Dpixel%3A120%2C60%2C120%2C60",
            "xywh=pixel:120,60,120,60%26xywh=0,0,1,1",
            "xywh=pixel:120%2C60%2,120,60",
            "xywh=pixel%FF120,60,120,60",
            "xywh=0,0,1,1&xywh=0,0,2,2",
        ]
        times = [f"00:0{i}.000" for i in range(len(values)+1)]
        refs = [IMG + "#" + value for value in values]
        obj = self.sequence(list(zip(times, times[1:], refs)))
        self.assertEqual([c["verified"] for c in obj["cues"]], [True, True] + [False]*5)
        self.assertEqual(obj["cues"][0]["crop"], obj["cues"][1]["crop"])
        self.assertEqual([i["code"] for i in obj["issues"]], ["fragment"]*5)

    def test_preview_boundary_and_errors(self):
        def extract(name, at):
            return subprocess.run([sys.executable, HERE / "atlas_audit.py",
                                   self.base / name, "--preview-at", at], capture_output=True)

        with Image.open(self.base / "atlases/Field Notes.jpg") as im:
            # The instant of transition belongs to the frame on the right.
            expected = im.convert("RGBA").crop((120, 0, 240, 60))
        good = extract("ready.vtt", "00:02.500")
        self.assertEqual(good.returncode, 0, good.stderr)
        with Image.open(BytesIO(good.stdout)) as actual:
            self.assertEqual(actual.size, (120, 60))
            self.assertEqual(actual.tobytes(), expected.tobytes())
        for at, code in [("00:02.100", b"overlap"), ("00:05.100", b"gap"),
                         ("00:06.000", b"unverified"), ("00:10.000", b"outside-window")]:
            bad = extract("damaged.vtt", at)
            self.assertEqual((bad.returncode, bad.stdout), (1, b""))
            self.assertIn(code, bad.stderr)

    def test_preview_decodes_image_body(self):
        atlas = self.base / "atlases/Field Notes.jpg"
        content = atlas.read_bytes()
        atlas.write_bytes(content[:len(content)//2])
        self.assertTrue(audit(self.base / "ready.vtt")["cues"][0]["verified"])
        proc = subprocess.run([sys.executable, HERE / "atlas_audit.py", self.base / "ready.vtt",
                               "--preview-at", "00:00.000"], capture_output=True)
        self.assertEqual((proc.returncode, proc.stdout), (1, b""))
        self.assertIn(b"cannot decode", proc.stderr)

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
