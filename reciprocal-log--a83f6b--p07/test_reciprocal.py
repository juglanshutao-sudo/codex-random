import csv
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import reciprocal as rl


EXAMPLES = sorted(Path(__file__).with_name('examples').glob('*.log'))


class LogTests(unittest.TestCase):
    def test_demo(self):
        result = rl.audit(EXAMPLES, 3)
        rows = {q.ref: f for q, f in result[3].items()}
        self.assertEqual(len(rows), 12)
        self.assertEqual(rows['A.log:4'].peers[0].ref, 'B.log:4')
        self.assertIn('A.log:5 sent report 579; C.log:4 copied 599', rows['A.log:5'].detail)
        self.assertEqual(rows['A.log:6'].status, 'no-submission')
        self.assertEqual(rows['A.log:7'].status, 'no-reciprocal')
        self.assertTrue(rows['B.log:5'].optional)
        self.assertEqual({q.ref for q in rows['C.log:5'].peers}, {'B.log:5', 'B.log:6'})
        self.assertEqual(rows['B.log:7'].status, 'unpaired-competing')
        self.assertEqual(rows['B.log:8'].peers[0].ref, 'C.log:6')
        self.assertTrue(rows['B.log:8'].peers[0].excluded)
        self.assertEqual(set(rl.clock_notes(result[2], result[3])), {'AA1TST'})

    def test_window_and_order(self):
        for paths in (EXAMPLES, EXAMPLES[::-1]):
            result = rl.audit(paths, 2)
            buf = io.StringIO()
            rl.report(result, 2, 'csv', buf)
            seen = list(csv.DictReader(io.StringIO(buf.getvalue())))
            self.assertEqual(seen[0]['source'], 'A.log:4')
            self.assertEqual(seen[0]['status'], 'confirmed')
            self.assertEqual(seen[-1]['source'], 'C.log:6')
        result = rl.audit(EXAMPLES, 1)
        self.assertEqual(next(f.status for q, f in result[3].items() if q.ref == 'A.log:4'), 'no-reciprocal')

    def test_input_validation(self):
        base = EXAMPLES[0].read_text()
        edits = [('0001', '2360'), ('2025-11-30', '2025-02-29'), ('CQ-WW-CW', 'CQ-WPX-CW'),
                 ('AA1TST 599', 'WRONG1 599'), ('599 05', '599 41'), ('14025 CW', '10106 CW'),
                 ('14025 CW', '14025 PH'), ('END-OF-LOG:', ''), ('3.0', '2.0')]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'bad.log'
            for token, replacement in edits:
                with self.subTest(token=token):
                    path.write_text(base.replace(token, replacement, 1))
                    with self.assertRaisesRegex(ValueError, 'bad.log:'):
                        rl.parse(path)
            process = subprocess.run([sys.executable, rl.__file__, str(EXAMPLES[1]), str(path)],
                                     capture_output=True)
            self.assertEqual(process.returncode, 2)
            self.assertEqual(process.stdout, b'')
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            rl.audit([EXAMPLES[0], EXAMPLES[0]], 3)

    def test_ssb_slash_calls_and_lowercase(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            records = [( 'A', 'X1AAA/P', 'Y2BBB', '28', '05'), ('B', 'Y2BBB', 'X1AAA/P', '5', '28')]
            paths = []
            for name, local, remote, sent, heard in records:
                path = folder / name
                path.write_text(f'START-OF-LOG: 3.0\nCONTEST: CQ-WW-SSB\nCALLSIGN: {local}\n'
                                f'qso: 3799 ph 2000-10-26 0711 {local.lower()} 59 {sent} {remote} 59 {heard} 1\nEND-OF-LOG:\n')
                paths.append(path)
            result = rl.audit(paths, 0)
            self.assertEqual([f.status for f in result[3].values()], ['confirmed', 'confirmed'])

    def test_bounded_dense_cluster(self):
        with tempfile.TemporaryDirectory() as folder:
            paths = []
            for origin in EXAMPLES[:2]:
                lines = origin.read_text().splitlines()
                path = Path(folder) / origin.name
                path.write_text('\n'.join([*lines[:3], *[lines[3]] * 45, lines[-1]]) + '\n')
                paths.append(path)
            result = rl.audit(paths, 3)
            self.assertEqual({f.status for f in result[3].values()}, {'ambiguous'})
            self.assertTrue(all(len(f.peers) == 45 and not f.optional for f in result[3].values()))
            for path in paths:
                lines = path.read_text().splitlines()
                path.write_text('\n'.join([*lines[:3], *[lines[3]] * 501, lines[-1]]) + '\n')
            result = rl.audit(paths, 3)
            self.assertEqual({f.status for f in result[3].values()}, {'manual-cluster'})


if __name__ == '__main__':
    unittest.main()
