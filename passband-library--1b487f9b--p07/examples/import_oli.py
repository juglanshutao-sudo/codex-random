"""Export two unaltered nonnegative Landsat 8 OLI response bands from ACOLITE's table."""
import argparse
import csv
import hashlib
import sys
from pathlib import Path

SHA = 'b72820699895966a13b0e7b07bf8d58a0e5a4672c3de6503371213f991380233'


def read_oli(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError('OLI 响应表 SHA-256 与核验的版本不同')
    curves = {}
    current = None
    for line in raw.decode('ascii').splitlines():
        if line.startswith(';; BAND '):
            band = line.split()[-1]
            current = curves.setdefault('OLI-' + band, []) if band in ('1', '8') else None
        elif current is not None and line.strip() and not line.startswith(';;'):
            x, y, *_ = line.split()
            current.append((x, y))
    return curves


def half_height_bounds(knots):
    curve = [(float(x), float(y)) for x, y in knots]
    half = max(y for x, y in curve) / 2
    crossings = [x + (half - y) * (xx - x) / (yy - y)
                 for (x, y), (xx, yy) in zip(curve, curve[1:]) if (y - half) * (yy - half) < 0]
    if len(crossings) != 2:
        raise ValueError('此配对高斯方法需要两个半峰交点')
    return crossings


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('table', type=Path)
    parser.add_argument('--gaussian', action='store_true', help='以左右半峰交点计算配对高斯的中心和 FWHM')
    args = parser.parse_args()
    curves = read_oli(args.table)
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(['name','center','fwhm','unit'] if args.gaussian else ['name','wavelength','response','unit'])
    for name, knots in curves.items():
        if args.gaussian:
            lo, hi = half_height_bounds(knots)
            out.writerow([name, (lo + hi) / 2, hi - lo, 'nm'])
        else:
            out.writerows((name, x, y, 'nm') for x, y in knots)
