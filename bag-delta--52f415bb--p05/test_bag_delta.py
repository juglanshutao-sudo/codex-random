import json
from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory
import unittest

from bag_delta import compare
from examples.make_demo import bag, demo

HERE = Path(__file__).resolve().parent


class Reconciliation(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.old, self.new = (self.base / n for n in ("before", "after"))

    def cli(self, *args):
        return run([sys.executable, "-B", str(HERE / "bag_delta.py"), str(self.old), str(self.new),
                    *map(str, args)], capture_output=True, text=True)

    def test_workflow(self):
        demo(self.base)
        out = self.base / "report.json"
        cli = self.cli("-o", out)
        self.assertEqual(cli.returncode, 1, cli.stderr)
        report = json.loads(out.read_text())
        comp = report["comparison"]
        self.assertEqual(comp["payload_paths"]["unchanged_count"], 1)
        self.assertEqual([x["path"] for x in comp["payload_paths"]["changed"]], ["data/specimen.csv"])
        groups = {g["kind"]: g for g in comp["content_groups"]}
        self.assertEqual(groups["duplicate_content"]["copy_count_change"], 1)
        self.assertEqual(groups["duplicate_content"]["after"], ["data/bin 1", "data/bin 2", "data/bin 3"])
        self.assertEqual(groups["unique_relocation_candidate"]["before"], ["data/old route.txt"])
        self.assertIn("data/maps/route 100%.txt", cli.stdout)

    def test_copy_volume_and_distinct_content(self):
        bag(self.old, {"keep": b"ABC", "lost": b"old", "from": b"move"})
        bag(self.new, {"keep": b"ABC", "second": b"ABC", "to": b"move",
                       "new1": b"novel", "new2": b"novel"})
        report, code = compare(self.old, self.new)
        self.assertEqual(code, 1)
        volume = report["comparison"]["content_volume_bytes"]
        self.assertEqual(volume, {"copy_bytes_gained": 13, "copy_bytes_lost": 3,
                                  "new_distinct_bytes": 5, "retired_distinct_bytes": 3})
        self.assertEqual(volume["copy_bytes_gained"] - volume["copy_bytes_lost"],
                         report["after"]["payload_bytes"] - report["before"]["payload_bytes"])

    def test_genuine_loc_bag(self):
        fixture = HERE / "examples/loc-basic"
        r, code = compare(fixture, fixture)
        self.assertEqual(code, 0, r)
        self.assertEqual(r["before"]["payload_bytes"], 6)
        self.assertEqual(r["comparison"]["payload_paths"]["unchanged_count"], 1)

    def test_tag_only_and_path_encoding(self):
        payload = {"space file": b"", " %0A": b"x", "a\nb\r": b"y", "é": b"1", "e\u0301": b"2"}
        bag(self.old, payload, ("sha256", "sha512"), "first")
        bag(self.new, dict(reversed(list(payload.items()))), ("sha512",), "second")
        report, code = compare(self.old, self.new)
        self.assertEqual(code, 0, report)
        self.assertEqual(report["comparison"]["content_groups"], [])
        self.assertTrue(report["comparison"]["tag_paths"]["changed"])

    def test_occupant_swaps(self):
        bag(self.old, {"A": b"1", "B": b"2"})
        bag(self.new, {"A": b"2", "B": b"1"})
        r, code = compare(self.old, self.new)
        self.assertEqual(code, 1)
        self.assertEqual(len(r["comparison"]["payload_paths"]["changed"]), 2)
        self.assertTrue(all(g["kind"] == "unique_relocation_candidate" for g in r["comparison"]["content_groups"]))

    def test_checksums_missing_extra_and_recovery(self):
        for root in [self.old, self.new]:
            bag(root, {"f": b"abc", "other": b"other"})
        (self.old / "data/f").write_bytes(b"bad")
        (self.old / "data/other").unlink()
        (self.new / "data/unlisted").write_bytes(b"")
        result = self.cli("--json")
        self.assertEqual(result.returncode, 2)
        report = json.loads(result.stdout)
        self.assertIsNone(report["comparison"])
        self.assertIn("checksum mismatch", str(report["before"]["errors"]))
        self.assertIn("missing", str(report["before"]["errors"]))
        self.assertIn("unlisted", str(report["after"]["errors"]))
        (self.old / "data/f").write_bytes(b"abc")
        (self.old / "data/other").write_bytes(b"other")
        (self.new / "data/unlisted").unlink()
        self.assertEqual(self.cli().returncode, 0)

    def test_fetch_checks_local_materialization_and_size(self):
        bag(self.old, {"space %": b"123"}, ("sha256", "sha512"))
        bag(self.new, {"space %": b"123"})
        spec = self.old / "fetch.txt"
        for line, expected in [
            ("https://example.org/a 3 data/space %25", 0),
            ("urn:example:archive - data/space %25", 0),
            ("https://example.org/a 4 data/space %25", 2),
            ("https://example.org/a - data/missing", 2),
            ("relative 3 data/space %25", 2),
            ("https://example.org/a - bagit.txt", 2),
        ]:
            with self.subTest(line=line):
                spec.write_text(line + "\n")
                report, status = compare(self.old, self.new)
                self.assertEqual(status, expected, report)
                if expected == 2:
                    self.assertIsNone(report["comparison"])

    def test_duplicate_manifest_entries(self):
        bag(self.old, {"x": b"x"})
        m = self.old / "manifest-sha256.txt"
        m.write_bytes(m.read_bytes() * 2)
        report, code = compare(self.old, self.old)
        self.assertEqual(code, 2)
        self.assertIn("duplicate path", str(report["before"]["errors"]))

    def test_scope_and_unsafe_output(self):
        bag(self.old, {"x": b"x"})
        bag(self.new, {})
        original = (self.old / "data/x").read_bytes()
        self.assertEqual(self.cli("-o", self.old / "data/x").returncode, 2)
        self.assertEqual((self.old / "data/x").read_bytes(), original)
        (self.old / "data/link").symlink_to(self.new)
        self.assertIn("unsupported filesystem object", str(compare(self.old, self.new)[0]))

    def test_tag_checksum_and_invalid_path(self):
        bag(self.old, {"x": b"x"})
        (self.old / "bag-info.txt").write_text("External-Identifier: new\n")
        m = self.old / "manifest-sha256.txt"
        m.write_text(m.read_text().replace("data/x", "data/../x"))
        report, code = compare(self.old, self.old)
        self.assertEqual(code, 2)
        self.assertIn("invalid path component", str(report["before"]["errors"]))
        self.assertIn("checksum mismatch 'bag-info.txt'", str(report["before"]["errors"]))


if __name__ == "__main__":
    unittest.main()
