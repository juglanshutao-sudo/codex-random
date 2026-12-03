"""Peer-review cases through the actual ENVI + CSV interface."""
import struct
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from passband import run


def sample_report(folder, centers, widths, dst, unit):
    multiplier = Decimal('0.001') if unit == 'µm' else Decimal(1)

    def encoded(numbers):
        return ','.join(str(Decimal(x) * multiplier) for x in numbers)

    header = folder / 'edge.hdr'
    header.write_text(f"""ENVI
file type = ENVI Spectral Library
samples = {len(centers)}
lines = 1
bands = 1
interleave = bsq
data type = 5
byte order = 0
wavelength units = {unit}
wavelength = {{{encoded(centers)}}}
fwhm = {{{encoded(widths)}}}
""", encoding='utf-8')
    header.with_suffix('.sli').write_bytes(struct.pack(f'<{len(centers)}d', *([0.73] * len(centers))))
    targets = folder / 'target.csv'
    targets.write_text(f'name,center,fwhm,unit\nedge,{encoded(dst)},{unit}\n', encoding='utf-8')
    return run(header, targets)['spectra'][0]['bands'][0]


class DecimalEdges(unittest.TestCase):
    def test_peer_edges_and_real_small_intervals(self):
        cases = [
            (['400'], ['1.2'], ['401.2','1.2'], 'no_overlap'),
            (['400','401.3'], ['1.3','1.3'], ['400.65','2.6'], 'full'),
            (['400'], ['1.2'], ['401.19999999999','1.2'], 'partial'),
            (['400','401.30000000001'], ['1.3','1.3'], ['400.65','2.6'], 'partial'),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            for cs, ws, dst, expected in cases:
                outputs = []
                for unit in ('nm','µm'):
                    with self.subTest(cs=cs, dst=dst, unit=unit):
                        b = sample_report(Path(tmp), cs, ws, dst, unit)
                        self.assertEqual(b['status'], expected)
                        fraction = b['valid']['length_fraction']
                        if expected == 'no_overlap':
                            self.assertIsNone(b['value'])
                            self.assertEqual(fraction, 0)
                        elif expected == 'full':
                            self.assertEqual(fraction, 1)
                        else:
                            self.assertGreater(fraction, 0)
                            self.assertLess(fraction, 1)
                        outputs.append(b)
                if len(outputs) == 2:
                    self.assertEqual(outputs[0], outputs[1])
