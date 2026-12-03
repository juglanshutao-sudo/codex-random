import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "examples"))
import make_demo as demo


class Forge(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.input = self.root / "inputs"
        demo.create(self.input)
        self.xml = self.input / "list.xml"
        self.out = self.root / "result"
        self.sources = ["clockj=inputs/clockj.zip", "clock=inputs/clock.zip"]

    def run_forge(self, sources=None):
        args = [sys.executable, str(ROOT / "clonezip.py"), "--machine", "clockj", "--xml", "inputs/list.xml", "--out", "result"]
        for s in (self.sources if sources is None else sources):
            args.extend(["--source", s])
        return subprocess.run(args, cwd=self.root, capture_output=True, text=True)

    def edit(self, fn):
        tree = ET.parse(self.xml)
        fn(tree.getroot())
        tree.write(self.xml)

    def check_block(self, needle, sources=None):
        r = self.run_forge(sources)
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn(needle, r.stderr)
        self.assertEqual(sorted(x.name for x in self.out.iterdir()), ["audit.json"])
        self.assertEqual(json.loads((self.out / "audit.json").read_text())["status"], "blocked")

    def test_rebuild_and_reopen(self):
        r = self.run_forge()
        self.assertEqual(r.returncode, 0, r.stderr)
        report = json.loads((self.out / "audit.json").read_text())
        self.assertEqual(report["device_refs_checked"], ["fixture_cpu"])
        self.assertEqual([x["match"] for x in report["members"]], ["name", "merge", "content_alias"])
        self.assertEqual(report["members"][2]["name_mismatches"][0]["member"], "pattern.u8")
        packed = self.out / "clockj.zip"
        self.assertEqual(hashlib.sha256(packed.read_bytes()).hexdigest(), report["archive_sha256"])
        with zipfile.ZipFile(packed) as z:
            self.assertEqual({k: z.read(k) for k in z.namelist()},
                             {"boot.u2": demo.CHILD, "tiles-j.u4": demo.PARENT, "pattern.u8": demo.ALIAS})

    def test_missing_volume(self):
        self.check_block("Missing required ROM", self.sources[:1])

    def test_wrong_only(self):
        demo.make_zip(self.input / "clock.zip", {"tiles-p.u4": demo.PARENT})
        self.check_block("pattern.u8")
        audit = json.loads((self.out / "audit.json").read_text())
        self.assertTrue(audit["members"][-1]["name_mismatches"])

    def test_corrupt_archive(self):
        (self.input / "clock.zip").write_bytes(b"broken")
        self.check_block("zip file")

    def test_chd(self):
        self.edit(lambda root: ET.SubElement(root[1], "disk", name="platter"))
        self.check_block("CHD")

    def test_external_device(self):
        self.edit(lambda root: demo.rom(root[2], "firmware", b"firmware"))
        self.check_block("external device assets")

    def test_chd_and_partial_set_preserve_member_evidence(self):
        self.edit(lambda root: ET.SubElement(root[1], "disk", name="missing-disc"))
        self.check_block("CHD", self.sources[:1])
        audit = json.loads((self.out / "audit.json").read_text())
        selected = {item["name"]: item["selected"] is not None for item in audit["members"]}
        self.assertEqual(selected, {"boot.u2": True, "tiles-j.u4": False, "pattern.u8": False})
        self.assertTrue(audit["members"][-1]["name_mismatches"])

    def test_unrelated_equal_size_chips_skip_decompression(self):
        with zipfile.ZipFile(self.input / "clockj.zip") as child:
            size = child.getinfo("boot.u2").file_size
        with zipfile.ZipFile(self.input / "clock.zip", "a") as parent:
            parent.writestr("unrelated-chip", b"x" * size)
        self.assertEqual(self.run_forge().returncode, 0)
        audit = json.loads((self.out / "audit.json").read_text())
        self.assertGreaterEqual(audit["scan"]["skipped_crc"], 1)
        self.assertTrue(audit["members"][-1]["name_mismatches"])

    def test_unknown_device(self):
        self.edit(lambda root: root.remove(root[2]))
        self.check_block("Device definition unavailable")

    def test_parent_cycle(self):
        self.edit(lambda root: root[0].set("cloneof", "clockj"))
        self.check_block("cycle")

    def test_missing_parent(self):
        self.edit(lambda root: root.remove(root[0]))
        self.check_block("Missing ancestor")

    def test_bios(self):
        self.edit(lambda root: ET.SubElement(root[1], "biosset", name="jp"))
        self.check_block("BIOS")

    def test_target_name(self):
        self.edit(lambda root: root[1][0].set("name", "../bad"))
        self.check_block("Unsupported target ROM name")

    def test_duplicate_conflict(self):
        self.edit(lambda root: demo.rom(root[1], "boot.u2", b"other version"))
        self.check_block("Conflicting target ROM name")

    def test_conflicting_sha1(self):
        self.edit(lambda root: root[1][0].set("sha1", "0" * 40))
        self.check_block("boot.u2")

    def test_nodump(self):
        self.edit(lambda root: root[1][0].set("status", "nodump"))
        self.check_block("Unsupported ROM state")

    def test_unrelated_source(self):
        self.check_block("outside target ancestry", ["elsewhere=inputs/clock.zip"])

    def test_existing_directory(self):
        self.out.mkdir()
        (self.out / "original").write_text("keep")
        self.assertEqual(self.run_forge().returncode, 2)
        self.assertEqual((self.out / "original").read_text(), "keep")

    def test_truncated_xml(self):
        self.xml.write_text("<mame>")
        self.check_block("no element found")


if __name__ == "__main__":
    unittest.main()
