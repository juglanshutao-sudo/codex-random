"""重建原创样库。两个合成样本专用于演示列覆盖、坏带、逐行缺测。"""
import struct
from pathlib import Path

root = Path(__file__).resolve().parent
root.joinpath('teaching.hdr').write_text('''ENVI
file type = ENVI Spectral Library
samples = 6
lines = 2
bands = 1
header offset = 8
data type = 4
interleave = bsq
byte order = 1
wavelength units = Micrometers
wavelength = {0.48, 0.49, 0.50,
  0.51, 0.52, 0.53}
fwhm = {0.010, 0.010, 0.010, 0.010, 0.010, 0.010}
bbl = {1, 1, 1, 1, 0, 1}
data ignore value = -9999
reflectance scale factor = 1000
spectra names = {样本 A, 样本 B}
''', encoding='utf-8')
root.joinpath('teaching.sli').write_bytes(b'LIBRARY\x00' + struct.pack('>12f', 180, 210, 360, 510, 600, 650, 480, 420, -9999, 300, 300, 265))
