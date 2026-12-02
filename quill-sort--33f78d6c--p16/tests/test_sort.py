import errno
import json
import os
from pathlib import Path
import random
import signal
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[1] / 'quill_sort.py'


class SortCLI(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.src = self.root / 'orders'
        self.out = self.root / 'sorted'
        self.scratch = self.root / 'scratch'
        self.scratch.mkdir()
        self.old = b'KEEP OLD SNAPSHOT\n'
        self.out.write_bytes(self.old)

    def invoke(self, *opts, ok=True, preexec_fn=None):
        proc = subprocess.run(
            [sys.executable, str(CLI), str(self.src), str(self.out), '--key', 'k',
             '--type', 'integer', '--run-bytes', '400', '--max-record-bytes', '160',
             '--fan-in', '3', '--temp-dir', str(self.scratch), *opts],
            capture_output=True, preexec_fn=preexec_fn)
        self.assertFalse(list(self.scratch.iterdir()))
        self.assertFalse(list(self.root.glob('.quill-result-*')))
        if ok:
            self.assertEqual(proc.returncode, 0, proc.stderr)
            return json.loads(proc.stdout)
        self.assertNotEqual(proc.returncode, 0)
        self.assertNotIn(b'Traceback', proc.stderr)
        self.assertEqual(self.out.read_bytes(), self.old)
        return proc.stderr.decode()

    def test_external_stable_randomized_fidelity_and_accounting(self):
        randomizer = random.Random(501)
        rows = [(' { "k": %d, "event":"%d" }' % (randomizer.choice([-1, 1, 0, 2**67]), i)).encode()
                + (b'\r\n' if i % 3 else b'\n') for i in range(540)]
        self.src.write_bytes(b''.join(rows))
        m = self.invoke('--run-records', '7')
        expected = b''.join(sorted(rows, key=lambda s: json.loads(s)['k']))
        self.assertEqual(self.out.read_bytes(), expected)
        self.assertGreaterEqual(m['merge_passes'], 3)
        self.assertLessEqual(m['peak_run_bytes'], 400)
        self.assertLessEqual(m['peak_run_records'], 7)
        self.assertLessEqual(m['peak_merge_inputs'], 3)
        self.assertEqual(m['records'], len(rows))
        self.assertEqual(m['temp_read_bytes'], m['temp_written_bytes'])
        self.assertEqual(m['output_bytes'], len(expected))
        self.assertEqual(m['input_bytes'], len(expected))
        self.assertGreater(m['temp_written_bytes'], len(expected))
        self.assertGreaterEqual(m['peak_temp_bytes'], len(expected))

    def test_text_unicode_final_lf_and_empty(self):
        self.src.write_bytes(b'')
        m = self.invoke()
        self.assertEqual((self.out.read_bytes(), m['records']), (b'', 0))
        lines = [json.dumps({'k': s}, ensure_ascii=False).encode() for s in ['雪', 'b', 'a']]
        self.src.write_bytes(b'\n'.join(lines))
        self.invoke('--type', 'string')
        self.assertEqual(self.out.read_bytes(), b'\n'.join(reversed(lines)) + b'\n')

    def test_bad_late_input_and_retry(self):
        valid = b'{"k":2}\n' * 100
        for tail in (b'{"k":null}', b'{}', b'[]', b'{"k":true}', b'{"k":2.0}',
                     b'{"k":1,"k":2}', b'{"k":NaN}', b'{"k":3, "s":"\xff"}', b'x'*10000):
            with self.subTest(tail=tail[:20]):
                self.src.write_bytes(valid + tail)
                self.assertIn('101', self.invoke(ok=False))
        self.src.write_bytes(valid)
        self.invoke()
        self.assertEqual(self.out.read_bytes(), valid)

    def test_disk_budget_and_retry(self):
        raw = b'{"k":1}\n' * 200
        self.src.write_bytes(raw)
        self.assertIn('temp', self.invoke('--temp-bytes', '1800', ok=False))
        m = self.invoke('--temp-bytes', '4000')
        self.assertLessEqual(m['peak_temp_bytes'], 4000)
        self.assertEqual(self.out.read_bytes(), raw)

    @unittest.skipUnless(os.name == 'posix', 'requires POSIX RLIMIT_FSIZE')
    def test_actual_os_write_failure(self):
        import resource
        def restrict_write():
            signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
            resource.setrlimit(resource.RLIMIT_FSIZE, (1024, 1024))
        self.src.write_bytes(b'{"k":3}\n' * 400)
        msg = self.invoke(ok=False, preexec_fn=restrict_write)
        self.assertIn(os.strerror(errno.EFBIG), msg)

    def test_inplace(self):
        self.src = self.out
        self.src.write_bytes(b'{"k":7}\n{"k":1}\n')
        self.invoke()
        self.assertEqual(self.out.read_bytes(), b'{"k":1}\n{"k":7}\n')


if __name__ == '__main__':
    unittest.main()
