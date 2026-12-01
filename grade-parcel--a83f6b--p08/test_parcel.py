import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

import grade_parcel as app
from cdl import ParcelError, read_collection

ROOT = Path(__file__).resolve().parent
COLLECTION = (ROOT / "examples/night-train.ccc").read_bytes()
SHOTS = (ROOT / "examples/shots.csv").read_bytes()


class Handoff(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.shots = self.base / "shots.csv"
        self.ccc = self.base / "looks.ccc"
        self.out = self.base / "deliver"
        self.shots.write_bytes(SHOTS)
        self.ccc.write_bytes(COLLECTION)

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "grade_parcel.py"), *map(str, args)],
                              capture_output=True, text=True, check=False)

    def test_pick_publish_readback(self):
        result = self.run_cli("audit", self.shots, self.ccc, "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(set(self.base.iterdir()), {self.shots, self.ccc})
        result2 = self.run_cli("pack", self.shots, self.ccc, self.out)
        self.assertEqual(result2.returncode, 0, result2.stderr)
        self.assertEqual((self.out / "manifest.json").read_text(), result.stdout)
        manifest = json.loads(result.stdout)
        self.assertTrue(any("LogC3" in v for v in manifest["collection_metadata_xml"]))
        expected = list(csv.DictReader(SHOTS.decode().splitlines()))
        self.assertEqual([i["shot"] for i in manifest["assignments"]], [i["shot"] for i in expected])
        for item, req in zip(manifest["assignments"], expected):
            data = (self.out / item["file"]).read_bytes()
            self.assertEqual(app.digest(data), item["sha256"])
            root = ET.fromstring(data)
            self.assertEqual(root.get("id"), req["grade_id"])
            for name, want in item["values"].items():
                self.assertEqual(root.find(".//{*}" + name).text.split(), want)
        self.assertEqual((self.out / "NT_021A.cc").read_bytes(), (self.out / "NT_041A.cc").read_bytes())

    def test_xml_cases(self):
        no_ns = COLLECTION.replace(b' xmlns="urn:ASC:CDL:v1.2"', b"")
        for raw in (no_ns, COLLECTION.replace(b"v1.2", b"v1.01")):
            parsed = read_collection(raw)
            self.assertEqual(len(parsed.grades), 2)
        for old, new, expected in [
            (b"cabin/warm", b"platform/cool", "duplicate grade"),
            (b"1.04 0.97 1.02", b"0 0.97 1.02", "Power must"),
            (b"1.04 0.97 1.02", b"1.04 0.97", "requires 3"),
            (b"0.83</", b"-0.5</", "non-negative"),
            (b"0.83</", b"NaN</", "invalid decimal"),
            (b"0.83</", b"1_2</", "invalid decimal"),
            (b"0.83</", b"1e5000</", "outside"),
            (b"<?xml version=\"1.0\" encoding=\"UTF-8\"?>", b"<!DOCTYPE ColorCorrectionCollection>", "DOCTYPE"),
            (b"<Power>", b"<Power>1 1 1</Power><Power>", "found 2"),
            (b"urn:ASC:CDL:v1.2", b"foreign", "namespace"),
        ]:
            with self.subTest(expected=expected):
                self.ccc.write_bytes(COLLECTION.replace(old, new))
                result = self.run_cli("pack", self.shots, self.ccc, self.out)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn(expected, result.stderr)
                self.assertFalse(self.out.exists())

    def test_prefixed_grade_preserves_extension_context(self):
        self.ccc.write_bytes((ROOT / "examples/prefixed.ccc").read_bytes())
        self.shots.write_bytes((ROOT / "examples/prefixed.csv").read_bytes())
        result = self.run_cli("pack", self.shots, self.ccc, self.out)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = (self.out / "Q_019.cc").read_bytes()
        self.assertIn(b"<ColorCorrection ", data)
        self.assertNotIn(b"<g:SOPNode", data)
        tree = ET.fromstring(data)
        self.assertEqual(tree.tag, "{urn:ASC:CDL:v1.2}ColorCorrection")
        self.assertEqual(tree.get("{urn:production:camera}id"), "int-07")
        memo = tree.find("{urn:production:camera}Memo")
        self.assertEqual(memo.find("{urn:production:camera}Filter").text, "ND.6")
        self.assertEqual(memo.find("Free").text, "Rain")
        self.assertEqual(tree.find(".//{urn:ASC:CDL:v1.2}Offset").text, "-0.013 0.021 +0.005")

    def test_csv_cases(self):
        for rows, expected in [
            ("", "no shots"), ("A1,cabin/warm\na1,cabin/warm", "collides"),
            ("../clip,cabin/warm", "invalid portable"), ("con,cabin/warm", "invalid portable"),
            ("A1,other", "shot 'A1'"), ("A1", "expected 2"), ('A1,"bad', "end of data")
        ]:
            with self.subTest(rows=rows):
                self.shots.write_text("shot,grade_id\n" + rows)
                result = self.run_cli("pack", self.shots, self.ccc, self.out)
                self.assertEqual(result.returncode, 1)
                self.assertIn(expected, result.stderr)
                self.assertFalse(self.out.exists())

    def test_existing_output_and_missing_source(self):
        self.out.mkdir()
        result = self.run_cli("pack", self.shots, self.ccc, self.out)
        self.assertEqual(result.returncode, 1)
        self.assertFalse(list(self.out.iterdir()))
        result = self.run_cli("audit", self.shots, self.base / "absent.ccc")
        self.assertEqual(result.returncode, 1)
        self.assertIn("absent.ccc", result.stderr)

    def test_staging_failure_rolls_back(self):
        manifest, collection = app.prepare(self.shots, self.ccc)
        write = Path.write_bytes

        def fail_second(path, data):
            if path.name == "NT_034B.cc":
                raise OSError("injected full disk")
            return write(path, data)

        with patch.object(Path, "write_bytes", fail_second), self.assertRaisesRegex(OSError, "full disk"):
            app.package(self.out, manifest, collection)
        self.assertEqual(set(self.base.iterdir()), {self.shots, self.ccc})

    def test_exclusive_publish_race(self):
        manifest, collection = app.prepare(self.shots, self.ccc)
        publish = app.publish_directory

        def raced(stage, dst):
            dst.mkdir()
            publish(stage, dst)

        with patch.object(app, "publish_directory", raced), self.assertRaises(OSError):
            app.package(self.out, manifest, collection)
        self.assertTrue(self.out.is_dir())
        self.assertFalse(list(self.out.iterdir()))
        self.assertFalse(list(self.base.glob(".grade-parcel-*")))


if __name__ == "__main__":
    unittest.main()
