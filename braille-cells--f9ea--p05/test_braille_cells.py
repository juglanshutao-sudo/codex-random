import json
import os
import stat
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
CLI = [sys.executable, str(ROOT / 'braille_cells.py')]


def cli(*args, data=b''):
    return subprocess.run([*CLI, *map(str, args)], input=data, capture_output=True)


class BrailleTests(unittest.TestCase):
    def test_known_cells(self):
        result = cli('decode', data=b' A#=\r\n\f')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, '⠀⠁⠼⠿\r\n\f'.encode())

    def test_every_cell_and_mixed_controls_roundtrip(self):
        data = bytes(range(32, 96)) + b'\r\r\n\n\f\f A   \r\n'
        proof = cli('decode', data=data)
        self.assertEqual(len(set(proof.stdout.decode()[:64])), 64)
        self.assertEqual(cli('encode', data=proof.stdout).stdout, data)

    def test_save_reopen_edit_and_restore(self):
        with tempfile.TemporaryDirectory() as location:
            proof = Path(location) / 'proof.txt'
            output = Path(location) / 'labels.brf'
            original = ROOT / 'examples/label-proofs.brf'
            self.assertEqual(cli('decode', original, '-o', proof).returncode, 0)
            self.assertEqual(cli('encode', proof, '-o', output).returncode, 0)
            self.assertEqual(original.read_bytes(), output.read_bytes())
            contents = proof.read_bytes().replace('⠁'.encode(), '⠃'.encode())
            proof.write_bytes(contents)
            self.assertEqual(cli('encode', proof, '-o', output).returncode, 0)
            self.assertEqual(output.read_bytes(), original.read_bytes().replace(b'A', b'B'))

    def test_layout_and_coordinates(self):
        data = b'A  \r\n\r\nBB\f\nBAD?\f'
        result = cli('check', '--width', 2, '--height', 2, '--json', data=data)
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual((report['pages'], report['form_feeds'], report['max_width'], report['max_height']), (2, 2, 4, 3))
        self.assertEqual([(i['kind'], i['page'], i['line'], i['cell']) for i in report['issues']],
                         [('width', 1, 1, 3), ('height', 1, 3, 1), ('width', 2, 2, 3)])

    def test_empty_and_terminal_pages(self):
        for data, expected in [(b'', (0, 0, 0)), (b'\f\f', (2, 2, 0)), (b'\n\f', (1, 1, 1)),
                               (b'A\r\n', (1, 0, 1)), (b'\f\r\n', (2, 1, 1)), (b'A\r\n\n', (1, 0, 2))]:
            with self.subTest(data=data):
                report = json.loads(cli('check', '--json', data=data).stdout)
                self.assertEqual((report['pages'], report['form_feeds'], report['max_height']), expected)
                self.assertEqual(report['ends_with_form_feed'], data.endswith(b'\f'))

    def test_invalid_utf8_and_eight_dot(self):
        data = '⠁\n\f⠀⡀'.encode() + b'\xff'
        result = cli('check', '--from', 'unicode', '--json', data=data)
        self.assertEqual(result.returncode, 1)
        self.assertEqual([(i['line'], i['page'], i['cell'], i['value']) for i in json.loads(result.stdout)['issues']],
                         [(1, 2, 2, 'U+2840'), (1, 2, 3, 'byte 0xFF')])
        self.assertEqual(cli('encode', data=data).stdout, b'')

    def test_rejection_preserves_existing_output(self):
        with tempfile.TemporaryDirectory() as location:
            destination = Path(location) / 'proof.txt'
            destination.write_bytes(b'KEEP')
            result = cli('decode', '-o', destination, data=b'A\fB\r\nCz')
            self.assertEqual(result.returncode, 1)
            self.assertIn(b'page 2, line 2, cell 2', result.stderr)
            self.assertEqual(result.stdout, b'')
            self.assertEqual(destination.read_bytes(), b'KEEP')

    @unittest.skipUnless(hasattr(os, 'mkfifo'), 'POSIX FIFO required')
    def test_existing_fifo_survives_output_attempt(self):
        with tempfile.TemporaryDirectory() as location:
            sink = Path(location) / 'sink'
            os.mkfifo(sink)
            result = cli('decode', '-o', sink, data=b'A')
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertTrue(stat.S_ISFIFO(sink.stat().st_mode))

    def test_cyclic_output_link_produces_io_error(self):
        with tempfile.TemporaryDirectory() as location:
            link = Path(location) / 'loop'
            link.symlink_to('loop')
            result = cli('decode', '-o', link, data=b'A')
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertNotIn(b'Traceback', result.stderr)
            self.assertEqual(os.readlink(link), 'loop')

    def test_inspect_cell_in_two_encodings(self):
        raw = b'A\r\n\f #=\r\n'
        args = ['inspect', '--page', 2, '--line', 1, '--cell', 2, '--json']
        brf = cli(*args, data=raw)
        self.assertEqual(brf.returncode, 0, brf.stderr)
        proof = cli('decode', data=raw).stdout
        unicode_result = cli(*args, '--from', 'unicode', data=proof)
        self.assertEqual(json.loads(brf.stdout), json.loads(unicode_result.stdout))
        result = json.loads(brf.stdout)
        self.assertEqual((result['brf'], result['codepoint'], result['dots']), ('#', 'U+283C', [3, 4, 5, 6]))
        self.assertEqual((result['line_width'], result['context_start'], result['context_brf']), (3, 1, ' #='))

    def test_inspect_trailing_blank_and_absent_positions(self):
        for page, line, cell in [(2, 1, 1), (1, 2, 1), (1, 1, 3)]:
            result = cli('inspect', '--page', page, '--line', line, '--cell', cell, data=b'A \f')
            self.assertEqual(result.returncode, 1)
            self.assertTrue(result.stderr)
        result = cli('inspect', '--page', 1, '--line', 1, '--cell', 2, data=b'A \f')
        self.assertEqual(result.returncode, 0)
        self.assertIn(b'no raised dots', result.stdout)

    def test_inspect_bad_cell_has_location(self):
        result = cli('inspect', '--page', 1, '--line', 1, '--cell', 1, data=b'\t')
        self.assertEqual(result.returncode, 1)
        self.assertIn(b'unsupported byte 0x09', result.stderr)

    def test_invalid_options_and_file_error(self):
        self.assertEqual(cli('check', '--width', 0).returncode, 2)
        self.assertEqual(cli('check', ROOT/'examples/missing.brf').returncode, 2)
        result = cli('check', data=b'\t\x00\xffz')
        self.assertEqual(result.returncode, 1)
        self.assertIn(b'page 1, line 1, cell 4', result.stdout)


if __name__ == '__main__':
    unittest.main()
