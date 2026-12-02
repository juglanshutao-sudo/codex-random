from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import subprocess
import sys
import unittest

from epoch_pair import audit, cutoff, epoch, scan, validate

ROOT = Path(__file__).resolve().parents[1]
LINES = (ROOT / 'examples/vallado.tle').read_text().splitlines()
A, B, C, D, E, F = LINES
LIMIT = cutoff('2004-02-01T00:00:00Z')


def changed(line, start, end, value):
    body = (line[:start] + value + line[end:])[:68]
    total = sum(body.count(str(n)) * n for n in range(1, 10)) + body.count('-')
    return body + str(total % 10)


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(dir=ROOT / 'tests')
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name)

    def archive(self, lines, name='x'):
        p = self.temp / name
        p.write_bytes(('\r\n'.join(lines)+'\r\n').encode())
        return p

    def test_historical_data(self):
        p = ROOT / 'examples/vallado.tle'
        report, chosen = audit([p], LIMIT)
        self.assertEqual([(x.catalog, x.start) for x in chosen], [('00005', 1), ('04632', 3)])
        self.assertEqual(report['rejected'], [])
        self.assertEqual(report['pairs'][-1]['status'], 'future')

    def test_epoch_day_zero_and_pivot(self):
        for s, expected in [('57001.00000000','1957-01-01'),('56001.00000000','2056-01-01'),
                            ('00000.00000000','1999-12-31'),('00366.99999999','2000-12-31')]:
            self.assertEqual(epoch(s).date().isoformat(), expected)
        self.assertEqual(epoch('00366.99999999').microsecond, 999136)
        for s in ['01366.25000000', '00367.00000000']:
            with self.assertRaises(ValueError):
                epoch(s)

    def test_equality_and_microsecond_before(self):
        p = self.archive([A,B])
        before = cutoff('2000-06-27T18:50:19.733567Z')
        exact = cutoff('2000-06-27T20:50:19.733568+02:00')
        self.assertEqual(len(audit([p], before)[1]), 0)
        self.assertEqual(len(audit([p], exact)[1]), 1)
        for invalid in ['2000-06-27', '2000-06-27T18:50:19', '2000-06-27T18:50:19+02:88']:
            with self.assertRaises(argparse.ArgumentTypeError):
                cutoff(invalid)

    def test_interrupted_pair_recovers(self):
        p = self.archive([A,C,D,E,F])
        pairs, rejected = scan(p)
        self.assertEqual([r.start for r in pairs], [2,4])
        self.assertEqual([(r['lines'],r['code']) for r in rejected], [([1],'missing-line-2')])

    def test_mismatched_and_missing_partners(self):
        first = self.archive([A,D,C], 'first')
        other = self.archive([D,A,B], 'other')
        report, chosen = audit([first,other], LIMIT)
        self.assertEqual([(x.path,x.start) for x in chosen], [(str(other),2)])
        self.assertEqual([r['code'] for r in report['rejected']],
                         ['catalog-mismatch','missing-line-2','orphan-line-2'])

    def test_fixed_columns_and_range(self):
        for wrong in [A+' ',A[:-1],A[:-1]+'0',changed(A,8,9,'X'),changed(A,23,24,' '),
                      changed(A,52,53,'+'),changed(B,8,16,'181.0000'),
                      changed(B,17,25,'360.0000'),changed(B,26,33,' 859667'),
                      changed(B,52,63,'00.00000000')]:
            with self.subTest(line=wrong), self.assertRaises(ValueError):
                validate(wrong)

    def test_equal_epoch_conflict_and_identical_copies(self):
        p = self.archive([A,B,A,B,changed(A,18,32,'00178.00000000'),B])
        report, chosen = audit([p], LIMIT)
        self.assertEqual([x['status'] for x in report['pairs']], ['selected','duplicate','superseded'])
        q = self.archive([A,changed(B,43,51,' 19.3265')], 'alt')
        for order in [[p,q],[q,p]]:
            report, chosen = audit(order, LIMIT)
            self.assertEqual(chosen, [])
            self.assertEqual(sum(x['status']=='conflict' for x in report['pairs']), 3)

    def test_names_crlf_blank_barrier_and_checksum_recovery(self):
        p = self.archive(['VANGUARD',A,B,'0 NAME',C,'',D,E,F[:-1]+'0',C,D])
        pairs, rejected = scan(p)
        self.assertEqual([x.start for x in pairs], [2,10])
        self.assertEqual({tuple(e['lines']) for e in rejected}, {(5,),(7,),(8,),(9,)})

    def test_output_roundtrip(self):
        p = self.archive(LINES)
        cmd = [sys.executable,'epoch_pair.py',str(p),'--as-of','2004-02-01T00:00:00Z']
        report = json.loads(subprocess.check_output(cmd, cwd=ROOT))
        wire = subprocess.run([*cmd,'--format','tle'],cwd=ROOT,capture_output=True,check=True)
        self.assertEqual(report['selected'], 2)
        self.assertEqual(wire.stdout.decode().splitlines(), LINES[:4])
        saved = self.temp / 'selected'
        saved.write_bytes(wire.stdout)
        self.assertEqual(scan(saved)[1], [])

    def test_alpha5_and_bad_prefix(self):
        p = self.archive([changed(A,2,7,'A0000'),changed(B,2,7,'A0000')])
        self.assertEqual(scan(p)[0][0].catalog, 'A0000')
        with self.assertRaises(ValueError):
            validate(changed(A,2,7,'I1234'))


if __name__ == '__main__':
    unittest.main()
