"""Independent comparison. Requires numpy and spectral 0.26; not needed for normal operation."""
import math
import sys
from pathlib import Path
import spectral
from spectral import BandResampler
from spectral.io import envi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from passband import read_library, read_band_table, overlaps, coverage, evaluate

lib = read_library(ROOT / 'examples/teaching.hdr')
spy = envi.open(str(ROOT / 'examples/teaching.hdr'), str(ROOT / 'examples/teaching.sli'))
assert list(spy.spectra[0]) == list(lib.rows[0])
targets = read_band_table(ROOT / 'examples/targets.csv')[:2]
model = BandResampler([b.center for b in lib.bands], [b.center for b in targets],
                      [b.width for b in lib.bands], [b.width for b in targets])
lib.good = [1] * len(lib.bands)  # 核对双方共有的无掩码模型
oracle = model([x / lib.scale for x in lib.rows[0]])
print(f'Spectral Python {spectral.__version__}；ENVI 首行原始值一致。')
for band, expected in zip(targets, oracle):
    m = overlaps(lib.bands, band)
    ours = evaluate(lib, lib.rows[0], band, m, coverage(((a, b) for _, a, b, _ in m), band))['value']
    print(f'{band.name}：独立库 {expected:.12f}，此实现 {ours:.12f}，|差| {abs(expected-ours):.3g}')
    assert math.isclose(ours, expected, abs_tol=2e-7)
