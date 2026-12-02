import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import delta_vellum as v

ROOT = Path(v.__file__).resolve().parent


class LineageTests(unittest.TestCase):
    def test_frozen_v1_program(self):
        base = (ROOT / "demo/baseline.bin").read_bytes()
        revision = (ROOT / "demo/revision.bin").read_bytes()
        old = (ROOT / "tests/fixtures/v1-update.vlm").read_bytes()
        self.assertEqual(v.process(old, base)[0], revision)
        fresh = v.make(base, revision)
        self.assertEqual(v.process(fresh, base)[0], revision)
        self.assertEqual((len(old), len(fresh)), (201, 130))

    def test_moved_unaligned_source(self):
        base = bytes(range(256))
        new = b"?" + base[7:163] + b"!"
        blob = v.make(base, new)
        _, info = v.process(blob, base, (0, len(new)))
        self.assertEqual(info["literal_bytes"], 2)
        span = info["range"]["spans"][1]
        self.assertEqual(span, dict(op="COPY", target_start=1, target_end=157, source_offset=7))

    def test_clipped_inspection_can_be_replayed(self):
        source = bytes(range(128))
        target = b"HEAD" + source[32:90] + b"TAIL"
        blob = v.make(source, target)
        for begin, end in [(0, 0), (2, 64), (0, 66), (11, 23), (66, 66)]:
            _, info = v.process(blob, region=(begin, end))
            out = bytearray()
            for span in info["range"]["spans"]:
                length = span["target_end"] - span["target_start"]
                if span["op"] == "COPY":
                    offset = span["source_offset"]
                    out.extend(source[offset:offset + length])
                else:
                    offset = span["patch_offset"]
                    out.extend(blob[offset:offset + length])
            self.assertEqual(bytes(out), target[begin:end])
        for invalid in [(-1, 0), (20, 18), (0, 67)]:
            with self.assertRaisesRegex(v.PatchError, "range"):
                v.process(blob, region=invalid)

    def test_many_spans_capped(self):
        first = v.make(b"", b"A" * 70)[:v.HEADER.size]
        blob = first + 70 * b"A\x00\x00\x00\x01A"
        _, info = v.process(blob, region=(0, 70))
        self.assertEqual(len(info["range"]["spans"]), 64)
        self.assertEqual(info["range"]["omitted_spans"], 6)

    def test_invert_and_guard_corrupt_forward(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            old, forward, reverse = (root / name for name in ("base", "forward", "reverse"))
            old.write_bytes(bytes(range(200)))
            target = bytes(range(100, 200)) + b"ADD"
            forward.write_bytes(v.make(old.read_bytes(), target))
            args = ["invert", str(old), str(forward), str(reverse)]
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(v.main(args), 0)
            good = reverse.read_bytes()
            self.assertEqual(v.process(good, target)[0], old.read_bytes())
            changed = bytearray(forward.read_bytes())
            changed[44] ^= 0x80
            forward.write_bytes(changed)
            with contextlib.redirect_stderr(io.StringIO()) as error:
                self.assertEqual(v.main(args), 2)
            self.assertIn("target SHA-256 mismatch", error.getvalue())
            self.assertEqual(reverse.read_bytes(), good)
