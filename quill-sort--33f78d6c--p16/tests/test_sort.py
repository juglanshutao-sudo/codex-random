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

    def invoke(self, *opts, ok=True, preexec_fn=None, pass_fds=()):
        proc = subprocess.run(
            [sys.executable, str(CLI), str(self.src), str(self.out), '--key', 'k',
             '--type', 'integer', '--run-bytes', '400', '--max-record-bytes', '160',
             '--fan-in', '3', '--temp-dir', str(self.scratch), *opts],
            capture_output=True, preexec_fn=preexec_fn, pass_fds=pass_fds)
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

    @unittest.skipUnless(os.name == 'posix', 'requires POSIX RLIMIT_NOFILE')
    def test_descriptor_budget(self):
        import resource
        def nofile(n):
            def limit():
                resource.setrlimit(resource.RLIMIT_NOFILE, (n, n))
            return limit
        rows = [b'{"k":%d,"id":%d}\n' % (i % 3, i) for i in range(40)]
        self.src.write_bytes(b''.join(rows))
        for limit in (16, 8, 6):
            with self.subTest(limit=limit):
                m = self.invoke('--fan-in', '16', '--run-records', '1', preexec_fn=nofile(limit))
                self.assertEqual(m['requested_fan_in'], 16)
                self.assertEqual(m['effective_fan_in'], limit - 4)
                self.assertEqual(m['peak_merge_inputs'], m['effective_fan_in'])
                self.assertEqual(self.out.read_bytes(), b''.join(sorted(rows, key=lambda r: json.loads(r)['k'])))
        self.out.write_bytes(self.old)
        self.assertIn('two input runs', self.invoke('--run-records', '1', preexec_fn=nofile(5), ok=False))
        self.assertIn('descriptors', self.invoke('--run-records', '1', preexec_fn=nofile(4), ok=False))
        with open(os.devnull, 'rb') as inherited:
            inherited_stats = self.invoke('--fan-in', '16', '--run-records', '1',
                                          preexec_fn=nofile(16), pass_fds=(inherited.fileno(),))
        self.assertEqual(inherited_stats['peak_merge_inputs'], 11)


    def test_merge_head_budget_and_exact_minimum(self):
        rows = [b'{"k":%d,"id":"%03d","note":"%s"}\n' %
                (i % 4, i, b'v' * (i % 17)) for i in range(60)]
        self.src.write_bytes(b''.join(rows))
        longest = max(map(len, rows))
        low = self.invoke('--merge-bytes', str(2*longest), '--fan-in', '12', '--run-records', '1')
        high = self.invoke('--fan-in', '12', '--run-records', '1')
        self.assertEqual(self.out.read_bytes(), b''.join(sorted(rows, key=lambda r: json.loads(r)['k'])))
        self.assertEqual(low['largest_record_bytes'], longest)
        self.assertEqual(low['effective_fan_in'], 2)
        self.assertGreater(low['peak_merge_head_bytes'], longest)
        self.assertLessEqual(low['peak_merge_head_bytes'], 2*longest)
        self.assertGreater(high['peak_merge_head_bytes'], low['peak_merge_head_bytes'])
        self.assertGreater(low['temp_written_bytes'], high['temp_written_bytes'])
        self.out.write_bytes(self.old)
        self.assertIn(str(2*longest), self.invoke('--merge-bytes', str(2*longest-1),
                                                  '--run-records', '1', ok=False))
        self.src.write_bytes(rows[0])
        one = self.invoke('--merge-bytes', str(len(rows[0])))
        self.assertEqual(one['peak_merge_head_bytes'], len(rows[0]))
        self.src.write_bytes(b'')
        self.assertEqual(self.invoke('--merge-bytes', '0')['peak_merge_head_bytes'], 0)

    def test_inplace(self):
        self.src = self.out
        self.src.write_bytes(b'{"k":7}\n{"k":1}\n')
        self.invoke()
        self.assertEqual(self.out.read_bytes(), b'{"k":1}\n{"k":7}\n')


if __name__ == '__main__':
    unittest.main()
