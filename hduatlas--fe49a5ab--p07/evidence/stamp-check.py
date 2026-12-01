"""Read the released stamp independently through the CFITSIO shared library."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from oracle import cfitsio_aperture, reference_pixels, reference_wcs

path = ROOT / "evidence" / "aperture-stamp.fits"
axes, exported = reference_pixels(path)
source = cfitsio_aperture()
coords = reference_wcs(path)
expected = [source[(y-1)*10+x-1] for y in range(3,6) for x in range(4,8)]
assert axes == [4,3] and exported == expected
assert coords == {"CRPIX1":1,"CRVAL1":4,"CDELT1":1,"CRPIX2":1,"CRVAL2":3,"CDELT2":1}
print("CFITSIO opened one 4 x 3 primary image; byte size", path.stat().st_size)
for i in range(0, len(exported), 4):
    print(*map(int, exported[i:i+4]))
print("12/12 pixels matched source HDU 2. Linear WCS maps stamp (1,1)..(4,3) to parent (4,3)..(7,5).")
print("WCS coefficients:", coords)
