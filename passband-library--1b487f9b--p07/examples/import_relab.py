"""用 NASA PDS RELAB c01ag0 的已校验原始表构建 ENVI 夹具。"""
import argparse
import hashlib
import struct
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('table', type=Path)
parser.add_argument('destination', type=Path, help='使用一个新目录保存输出')
args = parser.parse_args()
raw = args.table.read_bytes()
if hashlib.sha256(raw).hexdigest() != '23801ddeea1ce48fe72e8fda48cb13dc79ccc384f7d0a2ff8c18f14e242ac326':
    parser.error('表的 SHA-256 与所核验的 c01ag0 v1.1 数据不同')
# PDS4 label: 8-byte prefix; 226 fixed-width 21-byte records; trailing notes.
records = [raw[8 + i * 21:8 + (i + 1) * 21] for i in range(226)]
centers = [float(s[:9]) for s in records]
values = [float(s[9:19]) for s in records]
args.destination.mkdir(parents=True, exist_ok=False)
header = '''ENVI
file type = ENVI Spectral Library
lines = 1
bands = 1
samples = 226
interleave = bsq
data type = 5
byte order = 0
header offset = 0
wavelength units = nm
spectra names = {RELAB c01ag0}
'''
args.destination.joinpath('relab.hdr').write_text(header + 'wavelength = {' + ','.join(map(str, centers)) + '}\n')
args.destination.joinpath('relab.sli').write_bytes(struct.pack('<226d', *values))
# The source does not report per-channel FWHM. Explicit modelling assumption.
args.destination.joinpath('assumed-widths.csv').write_text('name,center,fwhm,unit\n' + ''.join(
    f'S{i},{c},10,nm\n' for i, c in enumerate(centers, 1)))
