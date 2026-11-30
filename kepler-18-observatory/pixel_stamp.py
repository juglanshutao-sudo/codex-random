"""Build the Kepler-18 Q1 median target-pixel stamp. Run with Python, NumPy and Pillow."""

import gzip
import hashlib
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image

from fetch_data import header, read_url

ROOT = Path(__file__).resolve().parent
PIXELS = ROOT / "data" / "pixels"
FILENAME = "kplr008644288-2009166043257_lpd-targ.fits.gz"
URL = "https://s3.amazonaws.com/stpubdata/kepler/public/target_pixel_files/0086/008644288/" + FILENAME
S3_ETAG = "61cc48a1c883c18534c73419c13febcd"


def read_fields(payload, offset, table):
    """Map numeric FITS binary-table columns onto the original, interleaved data."""
    row_bytes = int(table["NAXIS1"])
    rows = int(table["NAXIS2"])
    code_dtypes = {"D": ">f8", "E": ">f4", "J": ">i4"}
    relative = 0
    fields = {}
    for number in range(1, int(table["TFIELDS"]) + 1):
        count, code = re.fullmatch(r"(\d*)([DEJ])", table[f"TFORM{number}"]).groups()
        dtype = np.dtype(code_dtypes[code])
        repeats = int(count or 1)
        if repeats:
            fields[table[f"TTYPE{number}"]] = np.ndarray(
                (rows, repeats), dtype=dtype, buffer=payload,
                offset=offset + relative, strides=(row_bytes, dtype.itemsize))
        relative += repeats * dtype.itemsize
    assert relative == row_bytes
    return fields


def main():
    PIXELS.mkdir(parents=True, exist_ok=True)
    path = PIXELS / FILENAME
    original = path.read_bytes() if path.exists() else read_url(URL)
    if hashlib.md5(original).hexdigest() != S3_ETAG:
        raise ValueError("Compressed FITS checksum mismatch")
    if not path.exists():
        path.write_bytes(original)
    payload = gzip.decompress(original)
    primary, table_start = header(payload)
    table, offset = header(payload, table_start)
    assert primary["KEPLERID"] == "8644288" and primary["QUARTER"] == "1"
    assert re.search(rb"TUNIT5  = 'e-/s\s*'", payload[table_start:offset])
    fields = read_fields(payload, offset, table)
    width, height = (int(x) for x in table["TDIM5"].strip("()").split(","))
    n = int(table["NAXIS2"])
    good = (fields["QUALITY"][:, 0] == 0) & np.isfinite(fields["TIME"][:, 0])
    cube = fields["FLUX"][good].reshape((-1, height, width))
    values = [[float(np.median(x[np.isfinite(x)])) if np.isfinite(x).any() else None
               for x in row] for row in cube.transpose(1, 2, 0)]
    aperture_start = offset + ((int(table["NAXIS1"]) * n + 2879) // 2880) * 2880
    aperture, aperture_offset = header(payload, aperture_start)
    mask = np.frombuffer(payload, dtype=">i4", count=width * height, offset=aperture_offset)
    mask = mask.reshape((height, width))

    # The aperture WCS tangent point is the target's sky position to catalogue precision.
    for axis, name in [(1, "RA_OBJ"), (2, "DEC_OBJ")]:
        assert abs(float(aperture[f"CRVAL{axis}"]) - float(primary[name])) < 1e-6
        assert aperture[f"CRPIX{axis}P"] == "1" and float(aperture[f"CDELT{axis}P"]) == 1
    assert np.array_equal(mask != 0, np.isfinite(np.array(values, dtype=float)))
    product = {
        "target": "Kepler-18", "kic": 8644288, "quarter": int(primary["QUARTER"]),
        "credit": "NASA Kepler mission / MAST, Space Telescope Science Institute",
        "url": URL, "original_fits": "data/pixels/" + FILENAME,
        "sha256_compressed": hashlib.sha256(original).hexdigest(), "s3_etag": S3_ETAG,
        "hdu": table["EXTNAME"], "field": "FLUX", "units": "electrons per second",
        "aggregation": "Per-pixel median over finite calibrated FLUX values",
        "cadence": primary["OBSMODE"], "n_total": n, "n_used": int(good.sum()),
        "quality_filter": "QUALITY == 0 and TIME finite",
        "width": width, "height": height, "matrix": values,
        "n_finite_per_pixel": np.isfinite(cube).sum(axis=0).tolist(),
        "sap_aperture_mask": ((mask & 2) != 0).astype(int).tolist(),
        "module": int(primary["MODULE"]), "output": int(primary["OUTPUT"]),
        "channel": int(primary["CHANNEL"]),
        "origin": {"column": int(aperture["CRVAL1P"]), "row": int(aperture["CRVAL2P"])},
        "orientation": "matrix[y][x] starts at the lowest detector row and column. For a row-up display reverse matrix rows, keeping columns in order.",
        "target_pixel": {"x": float(aperture["CRPIX1"]) - 1, "y": float(aperture["CRPIX2"]) - 1,
                         "reference": "0-based pixel centres, aperture WCS sky reference at catalogue target position"},
        "preview": "data/pixels/median_stamp.png",
        "preview_scale": "asinh(FLUX/100), scaled to the maximum, greyscale, nearest neighbour, detector row up, missing pixels transparent",
    }
    (ROOT / "pixel_stamp.json").write_text(json.dumps(product, indent=2, allow_nan=False) + "\n")
    matrix = np.array(values, dtype=float)[::-1]
    brightness = np.arcsinh(np.nan_to_num(matrix) / 100)
    intensity = np.rint(255 * brightness / brightness.max()).clip(0, 255).astype("uint8")
    alpha = (np.isfinite(matrix) * 255).astype("uint8")
    image = Image.fromarray(np.stack([intensity, intensity, intensity, alpha], axis=-1))
    image.resize((width * 60, height * 60), Image.Resampling.NEAREST).save(PIXELS / "median_stamp.png")
    print(f"{width}×{height} detector pixels, {good.sum()}/{n} cadences, {np.isfinite(matrix).sum()} finite pixels")


if __name__ == "__main__":
    main()
