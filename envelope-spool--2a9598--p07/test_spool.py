import base64
from email import policy
from email.parser import BytesParser
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent
FIXTURE = ROOT / "examples" / "reading-room.mbox"


class SpoolTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.bundle = self.base / "box"
        self.source = self.base / "source"
        self.dest = self.base / "dest"

    def cli(self, *args, fail=False):
        p = subprocess.run([sys.executable, str(ROOT / "spool.py"), *map(str, args)],
                           capture_output=True, encoding="utf-8")
        self.assertEqual(p.returncode, int(fail), (p.stdout, p.stderr))
        return p.stderr if fail else p.stdout

    def split(self, raw):
        self.source.write_bytes(raw)
        self.cli("split", self.source, self.bundle)

    def reread(self):
        return json.loads((self.bundle / "manifest.json").read_text())

    def write_manifest(self, obj):
        (self.bundle / "manifest.json").write_text(json.dumps(obj))

    def test_fixture_files_and_reassembly(self):
        raw = FIXTURE.read_bytes()
        self.split(raw)
        rows = self.reread()["messages"]
        self.assertEqual([r["offset"] for r in rows], [0, 270, 499])
        for row in rows:
            start = row["offset"]
            piece = raw[start:start + row["record"]["bytes"]]
            self.assertTrue(piece.startswith(base64.b64decode(row["envelope_b64"])))
            self.assertEqual(hashlib.sha256(piece).hexdigest(), row["record"]["sha256"])
        parsed = [BytesParser(policy=policy.default).parsebytes((self.bundle / r["file"]).read_bytes()) for r in rows]
        self.assertEqual([msg["Subject"] for msg in parsed], ["Shelf 19 survey", "Film sample", "Closing note"])
        self.assertEqual(parsed[1].get_payload(decode=True), b"\x00\x01\xff\xfe")
        self.assertTrue(parsed[0].get_payload().startswith("From the east cabinet:\r\n>From"))
        self.assertFalse((self.bundle / "000003.eml").read_bytes().endswith(b"\n"))
        self.cli("verify", self.bundle, "--against", self.source)
        self.cli("pack", self.bundle, self.dest)
        self.assertEqual(raw, self.dest.read_bytes())

    def test_independent_random_binary_oracle(self):
        rng = random.Random(19742)
        records, expected = [], []
        for i in range(28):
            lines, originals = [], []
            for j in range(33):
                q = b">" * rng.randrange(9)
                text = rng.choice([b"From ", b"From:", b" From ", b"From", b"from "])
                line = q + text + bytes(rng.choice([0, 128, 255, 65, 13]) for _ in range(13))
                if (i, j) != (27, 32):
                    line += rng.choice([b"\n", b"\r\n"])
                originals.append(line)
                lines.append((b">" if text == b"From " else b"") + line)
            expected.append(b"".join(originals))
            records.append(f"From sender-{i} arbitrary date\n".encode() + b"".join(lines))
        raw = b"".join(records)
        self.split(raw)
        self.assertEqual([p.read_bytes() for p in sorted(self.bundle.glob("*.eml"))], expected)
        self.cli("pack", self.bundle, self.dest)
        self.assertEqual(raw, self.dest.read_bytes())

    def test_empty(self):
        self.split(b"")
        self.assertEqual(self.reread()["messages"], [])
        self.cli("pack", self.bundle, self.dest)
        self.assertEqual(self.dest.read_bytes(), b"")

    def test_empty_messages_and_envelope_at_eof(self):
        raw = b"From a\r\nFrom b\nFrom c"
        self.split(raw)
        self.assertEqual([p.read_bytes() for p in self.bundle.glob("*.eml")], [b""] * 3)
        self.cli("pack", self.bundle, self.dest)
        self.assertEqual(raw, self.dest.read_bytes())

    def test_preamble(self):
        self.source.write_bytes(b"prefix\nFrom sender\n")
        self.assertIn("offset 0", self.cli("split", self.source, self.bundle, fail=True))
        self.assertFalse(self.bundle.exists())

    def test_refuse_overwrite(self):
        self.split(FIXTURE.read_bytes())
        self.cli("split", self.source, self.bundle, fail=True)
        self.dest.write_bytes(b"keep this")
        self.cli("pack", self.bundle, self.dest, fail=True)
        self.assertEqual(self.dest.read_bytes(), b"keep this")

    def test_modified_missing_or_additional_eml(self):
        self.split(FIXTURE.read_bytes())
        extra = self.bundle / "extra.EML"
        extra.write_bytes(b"extra")
        self.assertIn("extra.EML", self.cli("verify", self.bundle, fail=True))
        extra.unlink()
        eml = self.bundle / "000002.eml"
        original = eml.read_bytes()
        eml.write_bytes(original.replace(b"Film", b"Filo"))
        self.assertIn("000002.eml", self.cli("pack", self.bundle, self.dest, fail=True))
        self.assertFalse(self.dest.exists())
        self.assertEqual(list(self.base.glob(".spool-*")), [])
        eml.unlink()
        self.assertIn("missing 000002.eml", self.cli("verify", self.bundle, fail=True))
        eml.write_bytes(original)
        self.cli("verify", self.bundle, "--against", self.source)

    def test_bad_manifest(self):
        self.split(FIXTURE.read_bytes())
        for key, value, fragment in [("file", "../source", "filename"), ("ordinal", True, "order"),
                                     ("offset", 10, "offset"), ("envelope_b64", "!", "base64")]:
            with self.subTest(key=key):
                m = self.reread()
                old = m["messages"][0][key]
                m["messages"][0][key] = value
                self.write_manifest(m)
                self.assertIn(fragment, self.cli("verify", self.bundle, fail=True))
                m["messages"][0][key] = old
                self.write_manifest(m)

    def test_wrong_original(self):
        self.split(FIXTURE.read_bytes())
        self.source.write_bytes(b"From other\n")
        self.assertIn("original differs", self.cli("verify", self.bundle, "--against", self.source, fail=True))

    def test_reorder_and_corrupt_envelope(self):
        self.split(FIXTURE.read_bytes())
        obj = self.reread()
        obj["messages"].reverse()
        self.write_manifest(obj)
        self.assertIn("order", self.cli("verify", self.bundle, fail=True))
        obj["messages"].reverse()
        row = obj["messages"][0]
        raw = base64.b64decode(row["envelope_b64"]).replace(b"archivist", b"ARCHIVIST")
        row["envelope_b64"] = base64.b64encode(raw).decode()
        self.write_manifest(obj)
        self.assertIn("record SHA-256", self.cli("verify", self.bundle, fail=True))


if __name__ == "__main__":
    unittest.main()
