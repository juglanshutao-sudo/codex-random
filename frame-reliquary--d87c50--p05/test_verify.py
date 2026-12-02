from hashlib import sha256
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from PIL import Image

import reliquary as fr
import verify_archive as audit
from make_samples import ROOT


@unittest.skipUnless(shutil.which("ffmpeg"), "archive audit needs FFmpeg")
class ArchiveAudit(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.src = ROOT / "samples" / "lantern-shoal.apng"
        self.out = Path(self.tmp.name) / "out"
        self.m = fr.export(self.src, self.out)

    def write_manifest(self):
        (self.out / "manifest.json").write_text(json.dumps(self.m), encoding="utf-8")

    def test_every_sample(self):
        self.assertEqual(audit.verify(self.src,self.out), (7,228480,"97/60"))
        for name in ("operations.apng", "operations-poster.apng"):
            source = self.src.with_name(name)
            target = self.out.with_name(name)
            fr.export(source, target)
            self.assertEqual(audit.verify(source,target), (4,12,"51/100"))

    def test_rehashed_pixel_change_detected_by_decoder(self):
        row = self.m["frames"][3]
        path = self.out / row["file"]
        with Image.open(path) as im:
            im.load()
            im.putpixel((7,9), (1,2,3,4))
            im.save(path)
        row["sha256"] = sha256(path.read_bytes()).hexdigest()
        self.write_manifest()
        with self.assertRaisesRegex(fr.Invalid, r"frame-00004.png at \(7,9\) R"):
            audit.verify(self.src,self.out)

    def test_source_control_forgery_and_unexpected_member(self):
        row = self.m["frames"][2]
        old = row["start_s"]
        row["start_s"] = "1"
        self.write_manifest()
        with self.assertRaisesRegex(fr.Invalid, "frame 2 start_s"):
            audit.verify(self.src,self.out)
        row["start_s"] = old
        self.write_manifest()
        (self.out/"frame-00008.png").touch()
        with self.assertRaisesRegex(fr.Invalid, "unexpected archive member"):
            audit.verify(self.src,self.out)

    def test_mutated_frame_digest_and_source(self):
        frame = self.out / "frame-00005.png"
        frame.write_bytes(frame.read_bytes() + b"\0")
        with self.assertRaisesRegex(fr.Invalid, "frame-00005.png SHA-256"):
            audit.verify(self.src,self.out)
        other = self.src.with_name("operations.apng")
        renamed = self.out.parent/self.src.name
        renamed.write_bytes(other.read_bytes())
        with self.assertRaisesRegex(fr.Invalid, "source_sha256"):
            audit.verify(renamed,self.out)
