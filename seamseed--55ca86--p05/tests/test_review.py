"""Regression cases for the independent product review."""
from pathlib import Path
import struct
import tempfile
import unittest

from seamseed import HEADER, audit, crc32c


def frame(samples, payload, ns=0, rate=20, encoding=3):
    sid = b'FDSN:XX_EXAMPLE__B_H_Z'
    header = HEADER.pack(b'MS', 3, 0, ns, 2024, 122, 0, 0, 0,
                         encoding, rate, samples, 0, 1, len(sid), 0, len(payload))
    data = bytearray(header + sid + payload)
    struct.pack_into('<I', data, 28, crc32c(data))
    return data


class ReviewRegression(unittest.TestCase):
    def check_data(self, contents, tolerance=1000):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / 'review.ms3'
            p.write_bytes(contents)
            return audit([p], tolerance)

    def test_capacity(self):
        for encoding, width in [(1, 2), (3, 4), (4, 4), (5, 8)]:
            with self.subTest(encoding=encoding):
                good = frame(1, bytes(width), encoding=encoding)
                bad = frame(1200, bytes(width), encoding=encoding)
                report = self.check_data(good + bad)
                correct, impossible = report['records']
                self.assertEqual(correct['coverage_status'], 'indexed')
                self.assertEqual(impossible['coverage_status'], 'excluded')
                self.assertEqual(impossible['issues'], ['sample_count_exceeds_payload'])
                self.assertEqual(impossible['offset'], len(good))
                self.assertEqual(impossible['crc_computed'], impossible['crc_stored'])
                self.assertEqual(impossible['payload_sample_capacity'], 1)
                self.assertEqual(report['sources'][0]['covered_ns'], '50000000')
                self.assertIsNone(impossible['end_exclusive_utc'])

    def test_contained_interval_classification(self):
        a = frame(2, bytes(8), rate=1)
        b = frame(1, bytes(4), ns=500000000, rate=1e8)
        for tolerance, kind in [(9, 'overlap'), (10, 'within_tolerance'), (1000, 'within_tolerance')]:
            with self.subTest(tolerance=tolerance):
                report = self.check_data(a + b, tolerance)
                seam = next(e for e in report['events'] if e['kind'] != 'rate_change')
                self.assertEqual(seam['kind'], kind)
                self.assertEqual(seam['signed_delta_ns'], '-10')
                self.assertEqual(seam['duration_ns'], '10')
                self.assertEqual(report['sources'][0]['covered_ns'], '2000000000')
