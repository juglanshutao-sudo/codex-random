"""Filesystem-level publication tests, including a synchronized race at commit."""
import json
import os
from pathlib import Path
import select
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).resolve().parents[1] / "leafdelta.py"

# Python emits audit events immediately before the actual filesystem operations.
# Gates only control timing. Production still opens, hashes and publishes real files.
WORKER = """
import os, runpy, sys
ready, release = map(int,sys.argv[1:3])
trigger = sys.argv[3]
sys.argv = sys.argv[4:]
def gate(event, args):
    global trigger
    if ((trigger == 'publish' and event in ('os.link','os.rename')) or
        (trigger == 'read_marker' and event == 'open' and args[0] == 'z-marker')):
        trigger = ''
        os.write(ready,b'1')
        if not os.read(release,1):
            raise RuntimeError('gate closed')
sys.addaudithook(gate)
runpy.run_path(sys.argv[0],run_name='__main__')
"""


class Gated:
    def __init__(self, trigger, *args):
        ready, child_ready = os.pipe()
        child_release, release = os.pipe()
        self.ready, self.release = ready, release
        try:
            self.proc = subprocess.Popen(
                [sys.executable, "-B", "-c", WORKER, str(child_ready), str(child_release),
                 trigger, str(CLI), *map(str, args)], pass_fds=(child_ready, child_release),
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        finally:
            os.close(child_ready)
            os.close(child_release)

    def wait_at_gate(self):
        if not select.select([self.ready], [], [], 8)[0] or os.read(self.ready,1) != b"1":
            raise AssertionError("real worker did not reach filesystem operation")

    def resume(self):
        os.write(self.release,b"1")

    def close(self):
        if self.proc.poll() is None:
            self.proc.kill()
        self.proc.communicate(timeout=5)
        os.close(self.ready)
        os.close(self.release)


class Publication(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.tree = self.work / "tree"
        self.tree.mkdir()
        self.path = self.tree / "archive item"
        self.path.write_text("edition 1")
        self.dest = self.work / "outside.json"

    def invoke(self, *args):
        return subprocess.run([sys.executable, "-B", str(CLI), *map(str,args)],
                              capture_output=True, text=True, timeout=10)

    def test_existing_snapshot_and_external_notes_survive_default(self):
        result = self.invoke("scan", self.tree, self.dest)
        self.assertEqual(result.returncode, 0, result.stderr)
        first = self.dest.read_bytes()
        self.path.write_text("edition 2")
        for existing in [first, b"handwritten transfer note\n"]:
            self.dest.write_bytes(existing)
            result = self.invoke("scan", self.tree, self.dest)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")
            self.assertEqual(self.dest.read_bytes(), existing)
        result = self.invoke("scan", self.tree, self.dest, "--replace")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(self.dest.read_bytes())["root"], result.stdout.strip())
        self.assertNotEqual(self.dest.read_bytes(), first)

    def test_destination_symlinks_have_explicit_semantics(self):
        referee = self.work / "notes"
        for dangling in (False, True):
            if not dangling:
                referee.write_text("notes")
            self.dest.symlink_to(referee)
            self.assertEqual(self.invoke("scan", self.tree, self.dest).returncode, 2)
            self.assertTrue(self.dest.is_symlink())
            self.assertEqual(self.invoke("scan", self.tree, self.dest, "--replace").returncode, 0)
            self.assertFalse(self.dest.is_symlink())
            self.assertEqual(referee.exists(), not dangling)
            if not dangling:
                self.assertEqual(referee.read_text(), "notes")
                referee.unlink()
            self.dest.unlink()

    def test_simultaneous_publish_has_one_winner(self):
        other = self.work / "other"
        other.mkdir()
        (other / "different").write_text("second scan")
        workers = []
        for source in (self.tree, other):
            w = Gated("publish", "scan", source, self.dest)
            self.addCleanup(w.close)
            workers.append(w)
        for w in workers:
            w.wait_at_gate()
        for w in workers:
            w.resume()
        results = [(w.proc.communicate(timeout=10), w.proc.returncode) for w in workers]
        self.assertEqual(sorted(code for _,code in results), [0,2])
        winner = next(out.strip() for (out, _),code in results if code == 0)
        self.assertEqual(json.loads(self.dest.read_bytes())["root"], winner)
        self.assertEqual(set(self.work.iterdir()), {self.dest, self.tree, other})

    def test_failed_explicit_replacement_preserves_complete_old_snapshot(self):
        self.assertEqual(self.invoke("scan", self.tree, self.dest).returncode, 0)
        first = self.dest.read_bytes()
        os.mkfifo(self.tree / "unsupported")
        result = self.invoke("scan", self.tree, self.dest, "--replace")
        self.assertEqual(result.returncode, 2)
        self.assertIn("unsupported", result.stderr)
        self.assertEqual(self.dest.read_bytes(), first)
