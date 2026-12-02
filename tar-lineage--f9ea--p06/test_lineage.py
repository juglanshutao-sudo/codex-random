import hashlib
import json
import tarfile
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from fixtures import archive

SCRIPT = Path(__file__).with_name("lineage.py")
F = lambda p, data="": (p, "file", data)
D = lambda p: (p, "dir", "")


class Replay(unittest.TestCase):
    def run_layers(self, layers, *options, success=True):
        with tempfile.TemporaryDirectory() as temp:
            paths = []
            for i, members in enumerate(layers, 1):
                file = Path(temp) / f"{i}.tar"
                file.write_bytes(archive(members))
                paths.append(file)
            result = subprocess.run([sys.executable, SCRIPT, *options, "--json", *paths],
                                    capture_output=True, text=True)
        if not success:
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")
            return result.stderr
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_spec_opaque_permutations(self):
        base = [F("a/b/c/bar"), F("ab/keep")]
        change = [D("a"), D("a/b"), D("a/b/c"), F("a/b/c/foo")]
        for members in (change + [F("a/.wh..wh..opq")], [F("a/.wh..wh..opq")] + change):
            report = self.run_layers([base, members], "list")
            expected = {"/", "/a", "/a/b", "/a/b/c", "/a/b/c/foo", "/ab", "/ab/keep"}
            self.assertEqual({e["path"] for e in report["entries"]}, expected)
            query = self.run_layers([base, members], "trace", "/a/b/c/bar")
            self.assertEqual(query["history"][-1]["cause"], "a/.wh..wh..opq")
            self.assertIsNone(query["entry"])

    def test_precise_directory_modification_time(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = []
            for idx, stamp in enumerate(["100.125000001", "200.125000009"]):
                path = Path(temp) / f"{idx}.tar"
                with tarfile.open(path, "w", format=tarfile.PAX_FORMAT) as tape:
                    header = tarfile.TarInfo("logs")
                    header.type = tarfile.DIRTYPE
                    header.pax_headers["mtime"] = stamp
                    tape.addfile(header)
                paths.append(path)
            proc = subprocess.run([sys.executable, SCRIPT, "trace", "logs", "--json", *paths],
                                  capture_output=True, text=True, check=True)
            history = json.loads(proc.stdout)["history"]
            self.assertEqual([e["entry"].get("mtime") for e in history],
                             ["100.125000001", "200.125000009"])
        trace = self.run_layers([[F("logs/a")]], "trace", "logs")
        self.assertNotIn("mtime", trace["entry"])
        self.assertEqual(self.run_layers([[F("logs/a")]], "trace", "logs/a")["entry"]["mtime"], "0")

    def test_late_invalid_tar_header_is_not_a_successful_partial_report(self):
        payload = bytearray(archive([F("valid", "yes"), F("invalid", "no")]))
        payload[1024 + 148:1024 + 156] = b"0000000 "
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "broken.tar"
            path.write_bytes(payload)
            proc = subprocess.run([sys.executable, SCRIPT, "list", "--json", path],
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2)
            self.assertEqual(proc.stdout, "")
            self.assertIn("end", proc.stderr)

    def test_trace_reads_only_requested_file_bodies_for_hashing(self):
        from measure_query import measure
        result = measure()
        self.assertEqual(result["payload_bytes_read"], 32000)
        self.assertEqual(result["query_result_sha256"],
                         "a0e79c44ba97f54b47bf8d751c303ea990388c0f5c655bab82a3a3b22086404b")

    def test_spec_explicit_removals(self):
        layers = [[F("file1"), F("a/file2"), D("b"), F("c/file3")],
                  [F(".wh.file1"), F("a/.wh.file2"), F(".wh.b"), F("file4")]]
        paths = {e["path"] for e in self.run_layers(layers, "list")["entries"]}
        self.assertEqual(paths, {"/", "/a", "/c", "/c/file3", "/file4"})

    def test_type_transitions_and_at(self):
        layers = [[F("cache/deep/old"), F("cached")], [F("cache", "leaf")],
                  [F("cache/k/new"), D("cache")]]
        trace = self.run_layers(layers, "trace", "/cache/deep/old", "--at", "2")
        self.assertEqual([e["action"] for e in trace["history"]], ["add", "ancestor-replaced"])
        self.assertEqual(trace["history"][-1]["cause"], "cache")
        at_base = self.run_layers(layers, "trace", "cache/deep", "--at", "1")
        self.assertTrue(at_base["entry"]["implicit"])
        final = self.run_layers(layers, "trace", "cache/k/new")
        self.assertEqual(final["entry"]["layer"], 3)

    def test_recreate_same_layer_and_hash(self):
        for members in ([F(".wh.app"), F("app", "new")], [F("app", "new"), F(".wh.app")]):
            trace = self.run_layers([[F("app", "old")], members], "trace", "app")
            self.assertEqual([e["action"] for e in trace["history"]], ["add", "whiteout", "add"])
            self.assertEqual(trace["entry"]["sha256"], hashlib.sha256(b"new").hexdigest())

    def test_invalid_inputs(self):
        cases = [([F("/a")], "relative"), ([F("a/../b")], "parent"),
                 ([F("x"), F("./x")], "duplicate"), ([F("f/c"), F("f")], "directory"),
                 ([F(".wh.x", "bad")], "empty"), ([F(".wh.")], "target")]
        for members, message in cases:
            with self.subTest(members=members):
                self.assertIn(message, self.run_layers([members], "list", success=False))

    def test_links_are_recorded_without_following(self):
        members = [("dest", "symlink", "/elsewhere"), ("alias", "hardlink", "file"), F("file")]
        self.assertEqual(self.run_layers([members], "trace", "dest")["entry"]["target"], "/elsewhere")
        self.assertEqual(self.run_layers([members], "trace", "alias")["entry"]["kind"], "hardlink")
        self.assertIn("directory", self.run_layers([members, [F("dest/data")]], "list", success=False))

    def test_root_opacity_and_missing_query(self):
        layers = [[F("a/b")], [F("new"), F(".wh..wh..opq")]]
        paths = {e["path"] for e in self.run_layers(layers, "list")["entries"]}
        self.assertEqual(paths, {"/", "/new"})
        self.assertEqual(self.run_layers(layers, "trace", "never")["history"], [])


if __name__ == "__main__":
    unittest.main()
