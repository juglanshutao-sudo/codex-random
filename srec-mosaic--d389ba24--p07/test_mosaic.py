import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import mosaic as m

ROOT = Path(__file__).parent
EX = ROOT / 'examples'


class Records(unittest.TestCase):
    def test_oracles(self):
        self.assertEqual(m.parse_record(b'S105FFFE1234B7'), (1, 65534, b'\x12\x34'))
        self.assertEqual(m.parse_record(b'S205010000AB4E'), (2, 65536, b'\xab'))
        for line in [b'S105FFFE1234B8', b'S405FFFE1234B7', b'S20100FC', b'S105FFFF1234B6']:
            with self.subTest(line=line), self.assertRaises(ValueError):
                m.parse_record(line)

    def test_sparse(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'image'
            p.write_text(m.encode(3, 0xffffffff, b'Z') + '\n' + m.encode(1, 0, b'A'))
            image, report, starts = m.inspect([p])
            self.assertEqual(starts, [])
            self.assertEqual(report['ranges'], [[0, 1], [0xffffffff, 1 << 32]])
            self.assertEqual(len(image), 2)
            with self.assertRaises(ValueError):
                m.select_width(image, None, '24')

    def test_record_sequence(self):
        data = m.encode(1, 2, b'X')
        for invalid in [[data, m.encode(5, 2)], [data, m.encode(9, 0), data],
                        [data, m.encode(5, 1), data], [m.encode(9, 0)]]:
            with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError):
                p = Path(d)/'bad'
                p.write_text('\n'.join(invalid))
                m.inspect([p])

    def test_conflict_preserves_image(self):
        with tempfile.TemporaryDirectory() as d:
            out, report = Path(d)/'out', Path(d)/'report'
            out.write_bytes(b'previous')
            code = m.main(['merge', str(EX/'lower.s19'), str(EX/'disagree.s19'),
                           '-o', str(out), '--report', str(report)])
            self.assertEqual(code, 2)
            self.assertEqual(out.read_bytes(), b'previous')
            variants = json.loads(report.read_text())['conflicts'][0]
            self.assertEqual(variants['address'], 65535)
            self.assertEqual({v['byte'] for v in variants['variants']}, {52, 171})

    def test_entry_disagreement(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'zero.s19'
            p.write_text(m.encode(1, 0, b'\x00') + '\n' + m.encode(9, 0))
            out = Path(d)/'merged'
            argv = ['merge', str(p), str(EX/'lower.s19'), '-o', str(out), '--report', d+'/report']
            self.assertEqual(m.main(argv), 2)
            self.assertFalse(out.exists())
            self.assertEqual(m.main(argv+['--entry', '0']), 0)
            self.assertEqual(m.inspect([out])[2], [0])


    def test_audit_matches_output_width(self):
        with tempfile.TemporaryDirectory() as d:
            for action in ('audit', 'merge'):
                argv = [action, str(EX/'lower.s19'), str(EX/'upper.s28'), '--report', d+'/report']
                if action == 'merge':
                    argv += ['-o', d+'/out']
                self.assertEqual(m.main(argv+['--width','16']), 1)
                self.assertEqual(m.main(argv+['--width','24']), 0)
                self.assertEqual(json.loads(Path(d,'report').read_text())['output_address_bits'], 24)

    def test_signature_across_format_and_holes(self):
        with tempfile.TemporaryDirectory() as d:
            directory = Path(d)
            def signature(file):
                image, report, starts = m.inspect([file])
                return m.address_signature(image, report['ranges'], starts[0] if starts else None)['sha256']
            a, b = directory/'a', directory/'b'
            a.write_text(m.encode(1,0,b'X')+'\n'+m.encode(3,0xffffffff,b'A'))
            expected = signature(a)
            self.assertEqual(m.main(['merge',str(a),'-o',str(b),'--chunk','1','--report',str(directory/'report')]),0)
            self.assertEqual(signature(b), expected)
            a.write_text(m.encode(3,0xffffffff,b'A')+'\n'+m.encode(1,0,b'X')+'\n'+m.encode(7,0))
            self.assertNotEqual(signature(a), expected)
            a.write_text(m.encode(3,0xfffffffe,b'A')+'\n'+m.encode(1,0,b'X'))
            self.assertNotEqual(signature(a), expected)

    @unittest.skipUnless(shutil.which('objcopy'), 'GNU objcopy unavailable')
    def test_objcopy_cross_read(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d)/'output.bin'
            subprocess.run(['objcopy', '-I', 'srec', '-O', 'binary', EX/'merged.s28', dest], check=True)
            self.assertEqual(dest.read_bytes(), bytes.fromhex('1234AB'))
            raw = Path(d)/'source.bin'
            raw.write_bytes(bytes(range(256))*2)
            srec = Path(d)/'foreign.s37'
            subprocess.run(['objcopy','-I','binary','-O','srec','--srec-forceS3',
                            '--change-addresses','0x10ff00',raw,srec],check=True)
            image, _, starts = m.inspect([srec])
            self.assertEqual(starts, [0x10ff00])
            self.assertEqual(bytes(next(iter(image[a])) for a in sorted(image)), raw.read_bytes())


if __name__ == '__main__':
    unittest.main()
