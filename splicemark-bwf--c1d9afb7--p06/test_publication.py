"""RIFF limits and all-or-nothing publication through the command-line entry."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from make_demo import recording

CLI = Path(__file__).with_name('splicemark.py').resolve()


class PublishTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.a, self.b = (self.folder / n for n in ('a.wav','b.wav'))
        self.out = self.folder / 'take'
        recording(self.a, 50000, 1, 16, 0, [(7,)])
        self.command = [sys.executable, CLI, 'assemble', '--mode', 'union',
                        '-o', self.out, self.a, self.b]

    def test_exact_riff_header_boundary(self):
        for frames, ok in [(1073741654, True), (1073741655, True),
                           (1073741656, True), (1073741657, False)]:
            recording(self.b, 50000, 1, 16, frames-1, [(3,)])
            res = subprocess.run([sys.executable, CLI, 'plan', '--mode', 'union', self.a, self.b],
                                 capture_output=True)
            self.assertEqual(res.returncode == 0, ok, (frames, res.stderr))
            if ok:
                self.assertEqual(json.loads(res.stdout)['frames'], frames)

    def test_racing_command_publishes_one_complete_set(self):
        recording(self.b, 50000, 1, 16, 900000, [(3,)])
        children = [subprocess.Popen(self.command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                    for _ in range(2)]
        for p in children:
            p.communicate(timeout=10)
        self.assertEqual(sorted(p.returncode for p in children), [0, 2])
        self.assertEqual({f.name for f in self.out.iterdir()}, {'map.json','audition.wav'})
        self.assertEqual(json.loads((self.out/'map.json').read_text())['frames'], 900001)

    @unittest.skipUnless(sys.platform.startswith('linux'), 'requires POSIX signals and RLIMIT_FSIZE')
    def test_kill_during_write_allows_exact_command_retry(self):
        recording(self.b, 50000, 1, 16, 900000, [(3,)])
        # The kernel enforces the byte limit. Hold the writer at SIGXFSZ so
        # the test can inspect the destination before killing the process.
        launcher = """
import os, resource, runpy, signal, sys
resource.setrlimit(resource.RLIMIT_FSIZE, (1048576, 1048576))
signal.signal(signal.SIGXFSZ, lambda *_: os.kill(os.getpid(), signal.SIGSTOP))
sys.argv.pop(0)
runpy.run_path(sys.argv[0], run_name='__main__')
"""
        with subprocess.Popen([sys.executable, '-c', launcher, *self.command[1:]],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as proc:
            try:
                deadline = time.monotonic() + 8
                while time.monotonic() < deadline:
                    pid, status = os.waitpid(proc.pid, os.WUNTRACED | os.WNOHANG)
                    if pid:
                        self.assertTrue(os.WIFSTOPPED(status), status)
                        break
                    time.sleep(.01)
                else:
                    self.fail('writer did not reach the file-size limit')
                self.assertFalse(self.out.exists(), 'unfinished output was published')
            finally:
                proc.kill()
                proc.wait(timeout=5)
        self.assertFalse(self.out.exists())
        subprocess.run(self.command, check=True, capture_output=True)
        self.assertEqual((self.out/'audition.wav').stat().st_size, 678+900001*4)

    def test_preserves_empty_existing_destination(self):
        self.out.mkdir()
        recording(self.b, 50000, 1, 16, 1, [(3,)])
        res = subprocess.run(self.command, capture_output=True)
        self.assertNotEqual(res.returncode, 0)
        self.assertEqual(list(self.out.iterdir()), [])


    def test_destination_created_after_staging_is_never_replaced(self):
        from splicemark import publish_directory
        stage = self.folder/'prepared'
        stage.mkdir()
        (stage/'complete').touch()
        self.out.mkdir()
        existing_inode = self.out.stat().st_ino
        with self.assertRaises(FileExistsError):
            publish_directory(stage, self.out)
        self.assertEqual(self.out.stat().st_ino, existing_inode)
        self.assertEqual(list(self.out.iterdir()), [])
        self.assertTrue((stage/'complete').exists())
