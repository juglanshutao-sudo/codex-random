import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import rebuild
from demo import audit, cli, replay, statuses


class AssetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.place = Path(self.temp.name)
        self.work = self.place / "work"
        shutil.copytree(HERE / "example", self.work)
        self.manifest = self.work / "build.json"

    def call(self, mode="build", *targets):
        return cli(self.work, mode, *targets)

    def fail(self, message, *targets):
        p = subprocess.run([sys.executable, "-B", str(HERE / "rebuild.py"), "build",
                            "-f", str(self.manifest), *targets], capture_output=True, text=True)
        self.assertEqual(p.returncode, 2, p)
        self.assertIn(message, p.stderr)
        self.assertNotIn("Traceback", p.stderr)

    def spec(self):
        return json.loads(self.manifest.read_bytes())

    def write_spec(self, spec):
        self.manifest.write_text(json.dumps(spec))

    def test_workflow_with_clean_oracle(self):
        self.assertTrue(replay(self.place)["incremental_equals_clean_bytes"])

    def test_explain_is_read_only_even_on_fresh_project(self):
        before = sorted(self.work.rglob("*"))
        planned = self.call("explain")
        self.assertEqual(before, sorted(self.work.rglob("*")))
        self.assertEqual(planned["targets"], self.call()["targets"])

    def test_partial_target_closure_skips_unrelated_missing_sources(self):
        (self.work / "source/station.json").unlink()
        self.assertEqual(statuses(self.call("build", "reader.txt")), {"reader.txt": "rebuild"})
        self.assertEqual([p.name for p in (self.work / "dist").iterdir()], ["reader.txt"])
        self.fail("station.json: missing input")

    def test_rule_edit_dependencies_and_tamper_repair(self):
        self.call()
        kit_hash = audit(self.work)
        spec = self.spec()
        spec["rules"]["reader.txt"]["action"]["separator"] = " / "
        self.write_spec(spec)
        first = self.call()
        self.assertIn("rule changed", first["targets"][0]["reasons"])
        last = (self.work / "dist/reader-kit.zip").read_bytes()
        self.assertNotEqual(kit_hash, rebuild.digest(last))
        (self.work / "dist/reader.txt").write_bytes(b"unexpected")
        repaired = self.call()
        self.assertEqual(repaired["targets"][0]["reasons"], ["output modified"])
        self.assertEqual(statuses(repaired)["reader-kit.zip"], "reuse")
        self.assertEqual((self.work / "dist/reader-kit.zip").read_bytes(), last)
        (self.work / "dist/station.json").unlink()
        self.assertIn("output missing", self.call("explain", "station.json")["targets"][0]["reasons"])

    def test_failure_and_retry_leave_prior_generation_intact(self):
        self.call()
        link = self.work / "dist"
        address = os.readlink(link)
        original = (link / "reader-kit.zip").read_bytes()
        (self.work / "source/check-in.txt").write_text("A real pending change\n")
        station = self.work / "source/station.json"
        station.write_text("{oops")
        self.fail("station.json:")
        self.assertEqual(os.readlink(link), address)
        self.assertEqual((link / "reader-kit.zip").read_bytes(), original)
        station.write_text('{"repaired":true}')
        self.call()
        self.assertNotEqual(os.readlink(link), address)
        audit(self.work)

    def test_killed_during_switch_then_retry(self):
        self.call()
        old = os.readlink(self.work / "dist")
        (self.work / "source/closing.txt").write_text("Moved headphones to drawer 4.\n")
        program = """import os, pathlib, sys
from unittest.mock import patch
import rebuild
with patch.object(rebuild.os, 'replace', side_effect=lambda *a: os._exit(61)):
    rebuild.run(pathlib.Path(sys.argv[1]), [], True)
"""
        p = subprocess.run([sys.executable, "-B", "-c", program, str(self.manifest)], cwd=HERE)
        self.assertEqual(p.returncode, 61)
        self.assertEqual(os.readlink(self.work / "dist"), old)
        self.call()
        audit(self.work)
        self.assertNotEqual(os.readlink(self.work / "dist"), old)

    def test_overlapping_processes_serialize_to_one_rebuild(self):
        cmd = [sys.executable, "-B", str(HERE / "rebuild.py"), "build", "--json", "-f", str(self.manifest)]
        children = [subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(6)]
        totals = []
        for p in children:
            out, err = p.communicate(timeout=12)
            self.assertEqual(p.returncode, 0, err)
            totals.append(list(statuses(json.loads(out)).values()).count("rebuild"))
        self.assertEqual(sorted(totals), [0, 0, 0, 0, 0, 4])
        audit(self.work)

    def test_name_checks_and_unmanaged_paths(self):
        spec = self.spec()
        original = self.manifest.read_bytes()
        for value, message in [("file:../x", "relative"), ("target:unknown", "invalid reference"),
                               ("file:dist/kit.zip", "invalid reference"), ("target:reader-kit.zip", "cycle")]:
            with self.subTest(value=value):
                spec["rules"]["reader.txt"]["inputs"][0] = value
                self.write_spec(spec)
                self.fail(message)
        self.manifest.write_bytes(original)
        (self.work / "dist").mkdir()
        self.fail("already exists")
        (self.work / "dist").rmdir()
        src = self.work / "source/station.json"
        src.unlink()
        src.symlink_to(self.place / "elsewhere")
        self.fail("unexpected symlink")

    def test_changed_or_missing_unselected_assets_are_never_committed_with_old_hashes(self):
        self.call()
        for mode in ("corrupt", "missing"):
            with self.subTest(mode=mode):
                out = self.work / "dist/reader.txt"
                if mode == "corrupt":
                    out.write_bytes(b"mismatched")
                else:
                    out.unlink()
                old = os.readlink(self.work / "dist")
                station = self.work / "source/station.json"
                station.write_text(json.dumps({"edit": mode}))
                self.fail("also select reader.txt", "station.json")
                self.assertEqual(os.readlink(self.work / "dist"), old)
                with self.assertRaises(subprocess.CalledProcessError):
                    self.call("explain", "station.json")
                self.call("build", "station.json", "reader.txt")
                self.call()
                clean = self.place / mode
                shutil.copytree(self.work, clean, ignore=shutil.ignore_patterns("dist", ".rebuild-trace"))
                cli(clean, "build")
                self.assertEqual(audit(clean), audit(self.work))
                for name in self.spec()["rules"]:
                    self.assertEqual((clean / "dist" / name).read_bytes(), (self.work / "dist" / name).read_bytes())

    def test_receipt_shows_cutoff_then_multihop_cause_without_reading_sources(self):
        self.call()
        station = self.work / "source/station.json"
        station.write_text(json.dumps(json.loads(station.read_text()), indent=3))
        built = self.call()
        self.assertEqual(self.call("trace")["targets"], built["targets"])
        events = {e["target"]: e for e in self.call("trace", "reader-kit.zip")["targets"]}
        station_event = events["station.json"]
        self.assertEqual(station_event["output_change"], "same")
        self.assertNotEqual(*station_event["input_changes"]["file:source/station.json"].values())
        self.assertIn("station.json", events["SHA256SUMS"]["dependencies"])
        self.assertEqual(events["SHA256SUMS"]["status"], "reuse")
        human = subprocess.check_output([sys.executable, "-B", str(HERE / "rebuild.py"), "trace",
                                         "reader-kit.zip", "-f", str(self.manifest)], text=True)
        self.assertIn("target:station.json rebuilt to identical bytes", human)
        version = os.readlink(self.work / "dist")
        self.call()
        self.assertEqual(os.readlink(self.work / "dist"), version)
        station.write_text('{"desk":"new"}')
        self.call()
        station.unlink()
        trace = self.call("trace", "reader-kit.zip")["targets"]
        events = {e["target"]: e for e in trace}
        self.assertEqual(events["reader-kit.zip"]["input_changes"]["target:SHA256SUMS"]["after"],
                         events["SHA256SUMS"]["sha256"])
        self.assertEqual(events["SHA256SUMS"]["input_changes"]["target:station.json"]["after"],
                         events["station.json"]["sha256"])
        with self.assertRaises(subprocess.CalledProcessError):
            self.call("trace", "absent")
        self.assertEqual([e["target"] for e in self.call("trace", "reader.txt")["targets"]], ["reader.txt"])

    def test_stale_rules_pruned_preserving_partial_targets(self):
        self.call()
        spec = self.spec()
        del spec["rules"]["reader-kit.zip"]
        spec["default"] = ["SHA256SUMS"]
        self.write_spec(spec)
        report = self.call("build", "reader.txt")
        self.assertEqual(report["removed"], ["reader-kit.zip"])
        self.assertFalse((self.work / "dist/reader-kit.zip").exists())
        self.assertTrue((self.work / "dist/station.json").is_file())

    def test_ambiguous_inputs_and_member_names_rejected(self):
        station = self.work / "source/station.json"
        station.write_text('{"a":1,"a":2}')
        self.fail("duplicate JSON key")
        spec = self.spec()
        spec["rules"]["reader-kit.zip"]["action"]["names"][0] = "reader.txt"
        self.write_spec(spec)
        self.fail("duplicate destination")
        spec["rules"]["reader-kit.zip"]["action"]["names"][0] = "reader.txt/data"
        self.write_spec(spec)
        self.fail("file and directory collide")


if __name__ == "__main__":
    unittest.main()
