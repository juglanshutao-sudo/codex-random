"""Durable compatibility, alias isolation, rollback and batch-path regressions."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from orchard import load_store, save

ROOT = Path(__file__).resolve().parent


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.store = self.folder / "world.json"

    def command(self, filename, scene, *flags):
        script = self.folder / filename
        script.write_text(scene, encoding="utf-8")
        return [sys.executable, str(ROOT / "orchard.py"), "run", str(script),
                "--store", str(self.store), *flags]

    def run_scene(self, scene, *flags):
        result = subprocess.run(self.command("scene", scene, *flags), capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_inline_archive_migrates_after_commit_with_stale_and_aliases(self):
        self.store.write_bytes((ROOT / "evidence/session.json").read_bytes())
        original = self.store.read_bytes()
        failed = subprocess.run(self.command("fail", "send east staged\ndeliver missing hill"),
                                capture_output=True, text=True)
        self.assertEqual(failed.returncode, 2)
        self.assertEqual(self.store.read_bytes(), original)
        events = json.loads(self.run_scene("send hill copies\ndeliver basket west\ndeliver copies east\nconverged",
                                          "--json"))
        self.assertEqual(events["trace"][1]["stale"], [["梨", "west", 1]])
        raw = json.loads(self.store.read_bytes())
        self.assertEqual(raw["schema"], "dot-orchard/2")
        self.assertEqual(raw["messages"]["copies"], raw["messages"]["graft"])
        self.assertEqual(len(raw["snapshots"]), 4)
        self.assertEqual(load_store(self.store).pack(), events["state"])

    def test_reject_malformed_archive_references_without_modification(self):
        self.run_scene("replicas a b\nadd a pear\nsend a visible\nremove a pear\nsend a empty")
        archive = json.loads(self.store.read_bytes())
        self.assertNotEqual(archive["messages"]["visible"], archive["messages"]["empty"])
        for ref in (False, -1, 2, "0", {}, []):
            with self.subTest(ref=ref):
                archive["messages"]["visible"] = ref
                save(self.store, archive)
                before = self.store.read_bytes()
                failed = subprocess.run(self.command("fail", "add a new"), capture_output=True, text=True)
                self.assertEqual(failed.returncode, 2)
                self.assertIn("snapshot reference", failed.stderr)
                self.assertEqual(self.store.read_bytes(), before)

    def test_summary_duplicate_load_and_transactional_concurrency(self):
        keys = [f"fruit-{i}" for i in range(64)]
        labels = [f"box-{i}" for i in range(128)]
        scene = ["replicas a b", *(f"add a {key}" for key in keys),
                 *(f"send a {label}" for label in labels)]
        receipt = json.loads(self.run_scene("\n".join(scene), "--summary"))
        self.assertEqual(receipt, {"commands": len(scene), "replicas": 2, "messages": 128, "snapshots": 1})
        world = load_store(self.store)
        expanded = self.folder / "v1.json"
        save(expanded, world.pack())
        self.assertLess(self.store.stat().st_size * 10, expanded.stat().st_size)
        self.assertIs(world.messages[labels[0]], world.messages[labels[-1]])
        commands = [
            self.command("left", "add a left\nsend a left", "--summary"),
            self.command("bad", "add a leaked\nsend a invalid\ndeliver unknown b", "--summary"),
            self.command("right", "add a right\nsend a right", "--summary"),
        ]
        processes = [subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                      text=True) for command in commands]
        results = [process.communicate(timeout=15) for process in processes]
        self.assertEqual([p.returncode for p in processes], [0, 2, 0], results)
        self.assertEqual(results[1][0], "")
        self.assertIn("line 3", results[1][1])
        self.run_scene("send a newest\ndeliver newest b\ndeliver box-127 b\nconverged", "--summary")
        world = load_store(self.store)
        self.assertEqual(world.nodes["a"].clock, {"a": 66})
        self.assertEqual(set(world.nodes["a"].live), {*keys, "left", "right"})
        self.assertEqual(set(world.messages), {*labels, "left", "right", "newest"})


if __name__ == "__main__":
    unittest.main()
