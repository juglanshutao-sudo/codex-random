"""Run from any directory. Temporary files stay in this project and are removed."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from examples.make_fixture import make, page, pages
from libogg_oracle import read as libogg_packets
from stitch import Inspector

EX = ROOT / 'examples'


def inspect(data, limit=1048576):
    return Inspector().run(data, limit)


def payload(data, packet):
    return b''.join(data[s['start']:s['end']] for s in packet['spans'])


def cli(*args):
    return subprocess.run([sys.executable, '-B', ROOT / 'ogg_stitch.py', *args], capture_output=True)


class Verify(unittest.TestCase):
    def test_fixture_rebuild(self):
        for name, data in make().items():
            self.assertEqual(data, (EX / name).read_bytes())

    def test_libogg_and_granule_attribution(self):
        for filename in ('interleaved.ogg', 'two-tones.opus'):
            data = (EX / filename).read_bytes()
            report = inspect(data)
            self.assertEqual(report['issues'], [])
            got = [(p['serial'], payload(data, p), -1 if p['granule'] is None else p['granule'])
                   for p in report['packets']]
            self.assertEqual(got, libogg_packets(data))
            print(filename, 'libogg serial/bytes/granule exact:', len(got), 'records',
                  'lengths', [len(body) for _, body, _ in got])

    def test_ffprobe_audio_packet_hashes(self):
        source = EX / 'two-tones.opus'
        output = subprocess.check_output(['ffprobe', '-v', 'error', '-show_packets', '-show_entries',
                                          'packet=size,data_hash', '-show_data_hash', 'sha256',
                                          '-of', 'json', source])
        external = [(int(p['size']), p['data_hash']) for p in json.loads(output)['packets']]
        data = source.read_bytes()
        rows = [payload(data, p) for p in inspect(data)['packets']]
        audio = [b for b in rows if not b.startswith((b'OpusHead', b'OpusTags'))]
        self.assertEqual(external, [(len(b), 'SHA256:' + hashlib.sha256(b).hexdigest()) for b in audio])
        print('FFprobe audio packets size/SHA-256 exact:', len(audio), 'across 2 Opus links')

    def test_damaged_recovery(self):
        for name in ('damaged.ogg', 'missing-page.ogg'):
            data = (EX / name).read_bytes()
            report = inspect(data)
            codes = [i['code'] for i in report['issues']]
            rows = {p['id']: p for p in report['packets']}
            self.assertIn('sequence_gap', codes)
            self.assertIn('orphan_continuation', codes)
            self.assertEqual([rows[k]['status'] for k in ('0/17/1', '0/17/2')], ['fragment'] * 2)
            self.assertEqual(rows['0/17/1']['end_page'], None)
            self.assertEqual(payload(data, rows['0/17/3']), b'end')
            self.assertEqual(payload(data, rows['1/51/1']), b'chain2')

    def test_corruption_of_other_serial_keeps_contiguous_packet(self):
        parts = pages()
        broken = bytearray(parts[3])
        broken[-1] ^= 1
        data = b"".join([*parts[:3], broken, *parts[4:]])
        report = inspect(data)
        spanning = next(p for p in report["packets"] if p["id"] == "0/17/1")
        self.assertEqual("intact", spanning["status"])
        self.assertEqual(bytes(range(255)), payload(data, spanning))

    def test_continuation_conflict(self):
        data = b''.join([pages()[0], pages()[2], page(17, 2, 4, 1, [1, 1], b'yz')])
        report = inspect(data)
        self.assertEqual([p['status'] for p in report['packets']],
                         ['intact', 'fragment', 'fragment', 'intact'])
        self.assertIn('continuation_required', [i['code'] for i in report['issues']])
        # A physical gap must not hide the fact that the adjacent sequence
        # numbers disagree about the boundary of the first packet.
        damaged = inspect(pages()[0] + pages()[2] + b'junk' + page(17, 2, 4, 1, [1, 1], b'yz'))
        self.assertEqual([p['status'] for p in damaged['packets']],
                         ['intact', 'fragment', 'fragment', 'intact'])

    def test_page_independent_payload_comparison(self):
        from compare_packets import compare
        header = b"A"
        a = page(17, 0, 2, 0, [1], header) + page(17, 1, 4, 8, [2, 2], b"abcd")
        b = (page(44, 0, 2, 0, [1], header) + page(44, 1, 0, 4, [2], b"ab") +
             page(44, 2, 4, 8, [2], b"cd"))
        self.assertTrue(compare(a, b)["equal"])
        changed = a[:-len(page(17, 1, 4, 8, [2, 2], b"abcd"))] + page(17, 1, 4, 8, [2, 2], b"abce")
        self.assertEqual(compare(b, changed)["first_difference"]["packet"], 2)
        with self.assertRaises(ValueError):
            compare(a, b[:-1])

    def test_flags_granule_sequence(self):
        a = pages()[0]
        data = b''.join([a, page(17, 1, 0, 9, [1], b'1'), page(17, 1, 0, 0, [1], b'x'),
                         page(17, 2, 0, 3, [1], b'2'), page(17, 3, 4, 3, [], b''),
                         page(17, 4, 0, 10, [1], b'q'), a])
        report = inspect(data)
        self.assertEqual([i['code'] for i in report['issues']],
                         ['sequence_backtrack', 'granule_regression', 'page_after_eos',
                          'serial_reused', 'missing_eos'])
        self.assertEqual([payload(data, p) for p in report['packets']], [b'A', b'1', b'2', b'A'])
        for body, code in [
            (page(17, 1, 0, 8, [255], b'q' * 255), 'granule_without_terminator'),
            (page(17, 1, 0, -1, [1], b'q'), 'granule_missing'),
            (page(17, 1, 4, -1, [255], b'q' * 255), 'eos_in_packet'),
            (a, 'duplicate_bos')
        ]:
            self.assertIn(code, [x['code'] for x in inspect(a + body)['issues']])

    def test_offset_limit_and_truncation(self):
        data = b'junk' + pages()[0]
        self.assertEqual(len(inspect(data, 4)['pages']), 1)
        self.assertTrue(inspect(data, 3)['issues'][0]['limit_reached'])
        for length, code in [(9, 'header_truncated'), (27, 'lacing_truncated'), (28, 'body_truncated')]:
            self.assertEqual(inspect(pages()[0][:length])['issues'][0]['code'], code)
        self.assertEqual(inspect(b'')['issues'][0]['code'], 'no_intact_packets')

    def test_cli_atomic_roundtrip(self):
        source = EX / 'interleaved.ogg'
        with tempfile.TemporaryDirectory(dir=ROOT) as directory:
            dest = Path(directory) / 'out'
            self.assertEqual(cli('inspect', source, '--json', '-o', dest).returncode, 0)
            report = json.loads(dest.read_text())
            data = source.read_bytes()
            for p in report['packets']:
                self.assertEqual(cli('extract', source, p['id'], '-o', dest).returncode, 0)
                self.assertEqual(dest.read_bytes(), payload(data, p))
            self.assertEqual(cli('extract', source, '0/17/1', '-o', dest).returncode, 0)
            self.assertEqual(dest.read_bytes(), bytes(range(255)))
            saved = dest.read_bytes()
            for bad in ('0/17/1', '0/17/2', '0/17/99'):
                self.assertEqual(cli('extract', EX / 'damaged.ogg', bad, '-o', dest).returncode, 2)
                self.assertEqual(dest.read_bytes(), saved)
            self.assertEqual(cli('inspect', EX / 'damaged.ogg').returncode, 1)
            self.assertEqual(cli('inspect', dest, '-o', dest).returncode, 2)
            self.assertEqual(cli('inspect', dest.with_suffix('.missing')).returncode, 2)
            self.assertEqual(sorted(Path(directory).iterdir()), [dest])


if __name__ == '__main__':
    unittest.main(verbosity=2)
