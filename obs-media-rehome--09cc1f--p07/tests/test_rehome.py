import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ENTRY = Path(__file__).resolve().parents[1] / "rehome.py"


def image(name, filename):
    return {"name": name, "id": "image_source", "settings": {"file": filename, "opaque": [1, False]}}


class Migration(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name)
        self.root = self.dir / "media"
        self.root.mkdir()
        self.source = self.dir / "input.json"
        self.output = self.dir / "output.json"

    def asset(self, name):
        asset = self.root / name
        asset.parent.mkdir(parents=True, exist_ok=True)
        asset.write_bytes(b'test fixture')
        return asset

    def collection(self, sources):
        doc = {"sources": sources, "groups": [{"settings": {"file": "/old/card.png"}}],
               "version": 2, "plugin_data": {"file": "do not change", "unicode": "片尾"}}
        self.source.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf8")
        return doc

    def run_cli(self, *args, expected=0, source=None, rules=None):
        cmd = [sys.executable, "-B", str(ENTRY), str(source or self.source), "--root", str(self.root)]
        if rules is not None:
            file = self.dir / "rules.json"
            file.write_text(json.dumps(rules), encoding="utf8")
            cmd.extend(["--config", str(file)])
        ret = subprocess.run([*cmd, *map(str, args)], text=True, capture_output=True)
        self.assertEqual(ret.returncode, expected, ret.stderr + ret.stdout)
        return json.loads(ret.stdout) if expected != 2 else ret.stderr

    def test_collection_round_trip_and_guards(self):
        shared = self.asset("西/card.png")
        right = self.asset("東/card.png")
        movie = self.asset("clips/intro.mp4")
        sources = [
            image("1", r"D:\Studio\unknown\card.png"),
            image("2", r"\\archive\assets\西\CARD.PNG"),
            image("3", r"\\archive\assets\西\CARD.PNG"),
            {"name": "film", "id": "ffmpeg_source", "settings": {"local_file": "/old/CUT/intro.mp4"}},
            {"name": "rtmp", "id": "ffmpeg_source", "settings": {"is_local_file": False,
             "local_file": "/old/card.png", "input": "rtmp://127.0.0.1/a?token=x"}},
            {"name": "plugin", "id": "x-image", "settings": {"file": "/old/card.png"}},
        ]
        original = self.collection(sources)
        before = self.source.read_bytes()
        preview = self.run_cli(expected=3)
        self.assertEqual([e["status"] for e in preview["entries"]],
                         ["ambiguous", "matched", "matched", "matched", "external", "unsupported_source"])
        self.assertEqual(set(preview["entries"][0]["candidates"]), {str(shared), str(right)})
        partial = self.dir / "partial.json"
        self.run_cli("--output", partial, expected=3)
        self.assertEqual(json.loads(partial.read_text())["sources"][0], sources[0])
        rules = {"mappings": [{"old": "/old/CUT", "new": "media/clips"}],
                 "bindings": [{"pointer": "/sources/0/settings/file",
                               "old": sources[0]["settings"]["file"], "new": str(right)}]}
        applied = self.run_cli("--output", self.output, rules=rules)
        self.assertEqual(applied["changed"], 4)
        self.assertEqual(self.source.read_bytes(), before)
        self.assertEqual(applied["counts"]["mapped"], 1)
        for i, v in enumerate([right, shared, shared]):
            sources[i]["settings"]["file"] = str(v)
        sources[3]["settings"]["local_file"] = str(movie)
        self.assertEqual(json.loads(self.output.read_text()), original)
        unchanged = self.dir / "again.json"
        rerun = self.run_cli("--output", unchanged, source=self.output, rules=rules)
        self.assertEqual(rerun["changed"], 0)
        self.assertEqual(unchanged.read_bytes(), self.output.read_bytes())
        self.assertIn("exist", self.run_cli("--output", self.output, expected=2))
        self.assertEqual(self.source.read_bytes(), before)

    def test_boundary_cases(self):
        self.asset("card.png")
        self.collection([image("uri", r"https://domain/path\card.png"), image("relative drive", "D:card.png"),
                         image("up", "/old/../card.png"), image("empty", ""), image("missing", "/old/gone.png"),
                         {"id": "image_source", "settings": []},
                         {"id": "ffmpeg_source", "settings": {"input": "rtsp://cam", "local_file": "/old/card.png"}}])
        report = self.run_cli(expected=3)
        self.assertEqual([e["status"] for e in report["entries"]],
                         ["external", "unsupported_path", "unsupported_path", "empty", "missing", "invalid_settings", "external"])

    def test_symlink_escape_and_stale_rules(self):
        outside = self.dir / "hidden.png"
        outside.touch()
        (self.root / "escapes.png").symlink_to(outside)
        self.collection([image("missing", "/old/escapes.png")])
        self.assertEqual(self.run_cli(expected=3)["counts"], {"missing": 1})
        bind = {"pointer": "/sources/0/settings/file", "old": "/wrong", "new": str(outside)}
        self.assertIn("超出", self.run_cli("--output", self.output, rules={"bindings": [bind]}, expected=2))
        bind["new"] = str(self.asset("valid.png"))
        self.assertIn("过期", self.run_cli("--output", self.output, rules={"bindings": [bind]}, expected=2))
        self.assertFalse(self.output.exists())

    def test_duplicate_data_and_wrong_shape(self):
        self.source.write_text('{"sources":[],"sources":[]}')
        self.assertIn("重复", self.run_cli(expected=2))
        self.source.write_text('{"items":[]}')
        self.assertIn("sources", self.run_cli(expected=2))

    def test_component_not_substring_and_mapping_precedence(self):
        media = self.asset("mapped/slot.mov")
        self.asset("another/slot.mov")
        self.collection([image("old", r"C:\Scenes\Ads\slot.mov")])
        opts = {"mappings": [{"old": "c:/Scenes/Ad", "new": "media/another"},
                             {"old": "c:/SCENES", "new": "media"},
                             {"old": "c:/scenes/ads", "new": "media/mapped"}]}
        report = self.run_cli(rules=opts)
        self.assertEqual(report["entries"][0]["new"], str(media))
        opts["mappings"].pop()
        self.assertEqual(self.run_cli(rules=opts, expected=3)["counts"], {"ambiguous": 1})

    def test_explicit_map_with_both_disks_online(self):
        old_dir = self.dir / "old"
        old_dir.mkdir()
        old = old_dir / "still-online.png"
        old.touch()
        destination = self.asset("copied/still-online.png")
        self.collection([image("live old disk", str(old))])
        mapping = {"mappings": [{"old": str(old_dir), "new": "media/copied"}]}
        first = self.run_cli("--output", self.output, rules=mapping)
        self.assertEqual(first["entries"][0]["new"], str(destination))
        self.assertEqual(self.run_cli(source=self.output, rules=mapping)["changed"], 0)

    def test_uuid_rules_guard_changed_source_and_duplicate_identity(self):
        first = image("a", "/old/duplicate.png")
        second = image("b", "/old/duplicate.png")
        first["uuid"], second["uuid"] = "first", "second"
        self.collection([second, first])
        asset = self.asset("moved/renamed.png")
        rule = {"uuid": "first", "field": "file", "old": "/old/duplicate.png", "new": str(asset)}
        rules = {"bindings": [rule]}
        result = self.run_cli(rules=rules, expected=3)
        self.assertEqual(result["entries"][1]["binding_anchor"], "uuid")
        self.assertEqual(result["entries"][1]["new"], str(asset))
        first["settings"]["file"] = "/new/other.png"
        self.collection([first, second])
        self.assertIn("过期", self.run_cli(rules=rules, expected=2))
        second["uuid"] = "first"
        self.collection([first, second])
        self.assertIn("不唯一", self.run_cli(rules=rules, expected=2))
        rule["uuid"] = "deleted"
        self.assertIn("过期", self.run_cli(rules=rules, expected=2))

    def test_legacy_warning_and_duplicate_legacy_with_shared_value(self):
        old = "/old/duplicate.png"
        asset = self.asset("valid.png")
        rule = {"pointer": "/sources/0/settings/file", "old": old, "new": str(asset)}
        self.collection([image("one", old)])
        self.assertIn("warnings", self.run_cli(rules={"bindings": [rule]}))
        self.collection([image("two", old), image("one", old)])
        msg = self.run_cli("--output", self.output, rules={"bindings": [rule]}, expected=2)
        self.assertIn("UUID", msg)
        self.assertFalse(self.output.exists())
