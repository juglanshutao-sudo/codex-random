import json
import os
from pathlib import Path
import tempfile
import unittest

from scripts.manifest_cases import forge_path
from test_v0 import ROOT, invoke


class CompletePathBoundary(unittest.TestCase):
    def test_ascii_and_utf8_file_and_directory_boundaries(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            for length in (4096, 4097):
                for kind in ('file', 'dir'):
                    for multibyte in (False, True):
                        with self.subTest(bytes=length, kind=kind, multibyte=multibyte):
                            area = Path(temp) / f'{length}-{kind}-{multibyte}'
                            area.mkdir()
                            repo = area / 'repo'
                            p = invoke('init', repo)
                            self.assertEqual(p.returncode, 0, p.stderr)
                            sid, parts = forge_path(repo, length, kind, multibyte)
                            check = invoke('verify', repo, sid)
                            expected = 0 if length == 4096 else 3
                            self.assertEqual(check.returncode, expected, check.stdout + check.stderr)
                            report = json.loads(check.stdout)
                            self.assertEqual(report['ok'], length == 4096)
                            target = area / 'target'
                            restored = invoke('restore', repo, sid, '--into', target)
                            self.assertEqual(restored.returncode, expected, restored.stdout + restored.stderr)
                            self.assertEqual(target.exists(), length == 4096)
                            if length == 4096:
                                # Traverse relative to directory fds; never pass the
                                # entire long OS path to open/stat in this oracle.
                                fd = os.open(target, os.O_RDONLY | os.O_DIRECTORY)
                                try:
                                    for index, name in enumerate(parts):
                                        flags = os.O_RDONLY | os.O_NOFOLLOW
                                        if kind == 'dir' or index < len(parts) - 1:
                                            flags |= os.O_DIRECTORY
                                        child = os.open(name, flags, dir_fd=fd)
                                        os.close(fd)
                                        fd = child
                                    if kind == 'file':
                                        self.assertEqual(os.read(fd, 1), b'')
                                finally:
                                    os.close(fd)
                            existing = area / 'existing'
                            existing.mkdir()
                            marker = existing / 'marker'
                            marker.write_bytes(b'preserve existing destination')
                            rejected = invoke('restore', repo, sid, '--into', existing)
                            self.assertNotEqual(rejected.returncode, 0)
                            self.assertEqual(marker.read_bytes(), b'preserve existing destination')
                            self.assertFalse(list(area.glob('.bv-restore-*')))


if __name__ == '__main__':
    unittest.main()
