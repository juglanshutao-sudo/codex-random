import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from make_demo import recording

CLI = Path(__file__).with_name('splicemark.py').resolve()


class VerifyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.a, self.b = [self.base/n for n in ('early.wav','late.wav')]
        self.out = self.base/'bundle'
        self.wav = self.out/'audition.wav'
        self.manifest = self.out/'map.json'
        recording(self.a, 96000, 1, 24, 86400*96000-2, [(10,), (11,), (12,), (13,), (14,)],
                  date='2024-02-29', time='23:59:59')
        recording(self.b, 96000, 2, 24, 0, [(5,-8),(6,-7)], date='2024-03-01', time='00:00:00')

    def cli(self, *args):
        return subprocess.run([sys.executable, CLI, *args], text=True, capture_output=True)

    def make(self, mode):
        r = self.cli('assemble', '--mode', mode, '-o', self.out, self.a, self.b)
        self.assertEqual(r.returncode, 0, r.stderr)

    def verify(self):
        return self.cli('verify', self.out, self.a, self.b)

    def change_audio(self, path, byte_index):
        data = bytearray(path.read_bytes())
        # These synthetic recordings use a unique 'data' chunk label.
        start = data.index(b'data') + 8
        data[start+byte_index] ^= 1
        path.write_bytes(data)
        return bytes(data[start:])

    def test_verify_cross_midnight_legacy_map_and_range_checksums(self):
        self.make('intersection')
        r = self.verify()
        self.assertEqual(r.returncode, 0, r.stderr)
        proof = json.loads(r.stdout)
        self.assertEqual((proof['frames'], proof['channels']), (2,3))
        expected = b''.join(v.to_bytes(3, 'little') for v in (12,13))
        self.assertEqual(proof['sources'][0]['selected_pcm_sha256'], hashlib.sha256(expected).hexdigest())
        self.assertEqual(proof['sources'][0]['source_frames'], [2,4])
        self.assertEqual(proof['sources'][1]['source_frames'], [0,2])

    def test_tampered_pcm_and_matching_manifest_digest_still_fail(self):
        self.make('intersection')
        raw = self.change_audio(self.wav, 9+6)
        m = json.loads(self.manifest.read_text())
        m['pcm_sha256'] = hashlib.sha256(raw).hexdigest()
        self.manifest.write_text(json.dumps(m))
        r = self.verify()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('output frame 1, channel 3', r.stderr)
        self.assertIn('source frame 1', r.stderr)

    def test_changed_source_and_padding(self):
        self.make('union')
        self.change_audio(self.b, 0)
        r = self.verify()
        self.assertIn('output frame 2, channel 2', r.stderr)
        self.change_audio(self.b, 0)
        self.change_audio(self.wav, 3)
        r = self.verify()
        self.assertIn('zero padding', r.stderr)

    def test_reject_manifest_and_time_reference_changes(self):
        self.make('intersection')
        original = self.manifest.read_text()
        for key, val in [('pad_before', 1), ('channels_out', [3]), ('file', 'different.wav')]:
            with self.subTest(key=key):
                m = json.loads(original)
                m['sources'][0][key] = val
                self.manifest.write_text(json.dumps(m))
                r = self.verify()
                self.assertIn(key, r.stderr)
        self.manifest.write_text(original)
        data = bytearray(self.wav.read_bytes())
        data[data.index(b'bext')+8+338] ^= 1
        self.wav.write_bytes(data)
        self.assertIn('start_reference', self.verify().stderr)

    def test_verify_archived_demo_and_report_hash_tamper(self):
        project = CLI.parent
        r = self.cli('verify', project/'demo/overlap', project/'demo/inputs/boom.wav',
                     project/'demo/inputs/room.wav')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.make('intersection')
        m = json.loads(self.manifest.read_text())
        m['pcm_sha256'] = 'a'*64
        self.manifest.write_text(json.dumps(m))
        self.assertIn('pcm_sha256', self.verify().stderr)


    def test_multiblock_union_checks_padded_and_active_lanes(self):
        # Across midnight, the later source begins partway through block 2.
        rate = 96000
        recording(self.a, rate, 1, 24, 86400*rate-67000,
                  ((i+100,) for i in range(80000)), date='2024-02-29', time='23:59:59')
        recording(self.b, rate, 2, 24, 0,
                  ((-i, i+7) for i in range(14001)), date='2024-03-01', time='00:00:00')
        self.make('union')
        result = self.verify()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['frames'], 81001)
        self.change_audio(self.wav, (81001-1)*9+6)
        r = self.verify()
        self.assertIn('output frame 81000, channel 3 differs from source frame 14000', r.stderr)
