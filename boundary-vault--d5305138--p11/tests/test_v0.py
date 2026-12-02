"""Pre-implementation specification: native framing and a real process workflow."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
NATIVE = ROOT / 'boundary_vault' / '_bin' / 'bv-chunker'


def invoke(*args, env=None):
    return subprocess.run([sys.executable, '-m', 'boundary_vault', *map(str, args)],
                          cwd=ROOT, env=env, capture_output=True, text=True)


class CoreContract(unittest.TestCase):
    def test_native_zero_run_frames_and_buffer_invariance(self):
        self.assertTrue(NATIVE.is_file(), 'native chunker has not been implemented/built')
        payload = b'\0' * (65536 * 2 + 123)
        expected = [65536, 65536, 123]
        for read_buffer in (1, 7, 4096, 8191, 65536):
            p = subprocess.run([str(NATIVE), '--read-buffer', str(read_buffer)],
                               input=payload, capture_output=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            position = 0
            chunks = []
            while True:
                self.assertGreaterEqual(len(p.stdout) - position, 4)
                size = struct.unpack('>I', p.stdout[position:position + 4])[0]
                position += 4
                if not size:
                    break
                chunks.append(p.stdout[position:position + size])
                position += size
            self.assertEqual(position, len(p.stdout))
            self.assertEqual([len(c) for c in chunks], expected)
            self.assertEqual(b''.join(chunks), payload)

    def test_cli_reopen_roundtrip_and_no_duplicate_object_growth(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            base = Path(tmp)
            source = base / 'source'
            source.mkdir()
            (source / 'empty').mkdir()
            (source / 'hello.txt').write_bytes(b'hello\n')
            repo = base / 'repo'
            p = invoke('init', repo)
            self.assertEqual(p.returncode, 0, p.stderr)
            a = invoke('snapshot', repo, source, '--label', 'first')
            self.assertEqual(a.returncode, 0, a.stderr)
            sid = json.loads(a.stdout)['snapshot']
            b = invoke('snapshot', repo, source, '--label', 'again')
            self.assertEqual(b.returncode, 0, b.stderr)
            self.assertEqual(json.loads(b.stdout)['new_object_bytes'], 0)
            v = invoke('verify', repo, '--all')
            self.assertEqual(v.returncode, 0, v.stdout + v.stderr)
            target = base / 'restored'
            r = invoke('restore', repo, sid, '--into', target)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual((target / 'hello.txt').read_bytes(), b'hello\n')
            self.assertTrue((target / 'empty').is_dir())


if __name__ == '__main__':
    unittest.main()
