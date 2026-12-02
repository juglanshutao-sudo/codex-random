import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
SAMPLE = (ROOT / 'evidence/libarchive-rescue.cpio').read_bytes()


def entry(name, data=b'', inode=3, links=1, device=0, mode=0o100644,
          magic=b'070701', checksum=None, name_padding=0, rdev=(0, 0)):
    name = name.encode() + bytes(1 + name_padding)
    if checksum is None:
        checksum = sum(data) if magic == b'070702' else 0
    fields = (inode, mode, 0, 0, links, 0, len(data), device, 0, *rdev, len(name), checksum)
    record = magic + b''.join(('%08x' % n).encode() for n in fields) + name
    record += bytes(-len(record) % 4) + data
    return record + bytes(-len(record) % 4)


def run(raw, *args):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'initramfs.cpio'
        path.write_bytes(raw)
        return subprocess.run([sys.executable, str(ROOT / 'inode_ledger.py'), str(path), *args],
                              capture_output=True, text=True, cwd=directory)


class LedgerTest(unittest.TestCase):
    def report(self, raw, *args, exit_code=0):
        result = run(raw, '--json', *args)
        self.assertEqual(result.returncode, exit_code, result.stderr)
        return json.loads(result.stdout)

    def test_device_numbers_identify_the_same_linked_device(self):
        raw = entry('tty0', links=2, mode=0o020600, rdev=(4, 0))
        same = entry('console', links=2, mode=0o020600, rdev=(4, 0))
        changed = entry('console', links=2, mode=0o020600, rdev=(4, 1))
        self.assertEqual(self.report(raw + same, '--strict')['findings'], [])
        finding = self.report(raw + changed, '--strict', exit_code=1)['findings'][0]
        self.assertEqual((finding['code'], finding['members']), ('rdev-conflict', [1, 2]))

    def test_symlink_target_cannot_contain_nul(self):
        result = run(entry('link', b'one\x00two', mode=0o120777), '--strict')
        self.assertEqual(result.returncode, 2)
        self.assertIn('offset 0', result.stderr)
        self.assertIn('NUL', result.stderr)

    def test_streamed_segments_match_full_manifest_and_signal_completion(self):
        raw = SAMPLE + entry('tail', inode=7, links=2)
        full = self.report(raw)
        streamed = run(raw, '--segments-jsonl', '--strict')
        self.assertEqual(streamed.returncode, 1)
        records = [json.loads(line) for line in streamed.stdout.splitlines()]
        self.assertEqual([r['segment'] for r in records[:-1]], full['segments'])
        self.assertEqual([f for r in records[:-1] for f in r['findings']], full['findings'])
        self.assertEqual(records[-1], dict(kind='complete', segments=2, findings=1))
        broken = run(SAMPLE + b'broken', '--segments-jsonl')
        self.assertEqual(broken.returncode, 2)
        self.assertEqual([json.loads(s)['kind'] for s in broken.stdout.splitlines()], ['segment'])

    def test_real_writer_last_carrier(self):
        result = self.report(SAMPLE)
        rows = result['segments'][0]['members']
        self.assertEqual([r['name'] for r in rows], ['bin/rescue-shell', 'bin/sh'])
        self.assertEqual([r['stored_size'] for r in rows], [0, 16])
        self.assertEqual([r['logical_size'] for r in rows], [16, 16])
        self.assertEqual(rows[0]['source'], 2)
        self.assertEqual(rows[0]['sha256'], hashlib.sha256(b'initramfs check\n').hexdigest())
        self.assertEqual(result['findings'], [])

    def test_trailer_and_device_partition(self):
        extra = entry('another', b'other', inode=53, links=2) + entry('alias', inode=53, links=2)
        extra += entry('external', b'elsewhere', inode=53, links=2, device=4)
        report = self.report(SAMPLE + extra)
        first, second = report['segments']
        self.assertTrue(first['trailer'])
        self.assertFalse(second['trailer'])
        self.assertEqual([r['logical_size'] for r in second['members']], [5, 5, 9])
        self.assertEqual([r['source'] for r in second['members']], [1, 1, 3])
        self.assertEqual([f['code'] for f in report['findings']], ['partial-group'])

    def test_replacement_and_strict_exit(self):
        raw = entry('a', b'old', links=2) + entry('b', b'new!', links=2)
        report = self.report(raw, '--strict', exit_code=1)
        self.assertEqual(report['findings'][0]['code'], 'payload-replaced')
        self.assertEqual([r['source'] for r in report['segments'][0]['members']], [2, 2])
        self.assertEqual(run(raw).returncode, 0)

    def test_empty_and_unknown(self):
        raw = entry('a', links=2) + entry('b', links=2) + entry('partial', inode=4, links=2)
        rows = self.report(raw)['segments'][0]['members']
        self.assertEqual([r['logical_size'] for r in rows], [0, 0, None])
        self.assertEqual(rows[0]['sha256'], hashlib.sha256(b'').hexdigest())
        self.assertIsNone(rows[2]['sha256'])

    def test_crc_symlink_and_directory(self):
        raw = entry('etc', mode=0o040755, links=3)
        raw += entry('shell', b'bin/sh', mode=0o120777, magic=b'070702', name_padding=3)
        report = self.report(raw)
        self.assertEqual(report['findings'], [])
        directory, link = report['segments'][0]['members']
        self.assertIsNone(directory['sha256'])
        self.assertEqual(link['target'], 'bin/sh')

    def test_corrupt_or_truncated_input(self):
        for raw in (b'xyz', entry('a', b'bad', magic=b'070702', checksum=0), SAMPLE[:240],
                    entry('TRAILER!!!', b'x'), entry('a') + b'garbage',
                    entry('nonempty-dir', b'x', mode=0o040755)):
            with self.subTest(length=len(raw)):
                result = run(raw, '--json')
                self.assertEqual(result.returncode, 2)
                self.assertIn('offset', result.stderr)
                self.assertEqual(result.stdout, '')


if __name__ == '__main__':
    unittest.main()
