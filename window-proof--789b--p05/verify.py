"""Exercise the shipped commands, reopen all output types and compare two implementations."""
import csv
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import tempfile
import numpy as np
import PIL
from PIL import Image
import pydicom
from pydicom.pixels import apply_modality_lut, apply_windowing
from pydicom.uid import ImplicitVRLittleEndian
from phantom import phantom, serialize

ROOT = Path(__file__).resolve().parent
RUN = ROOT / "run.sh"


def run(*args, success=True, contains=None):
    p = subprocess.run(["bash", str(RUN), *map(str, args)], text=True, capture_output=True)
    assert p.returncode == (0 if success else 2), (args, p.returncode, p.stderr)
    if contains:
        assert contains in p.stderr, (contains, p.stderr)


def rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def oracle(ds, index):
    # pydicom returns window output spanning the theoretical modality domain.
    # Convert that span to a normalized interval before checking the PNG.
    stored = ds.pixel_array
    modality = apply_modality_lut(stored, ds)
    output = apply_windowing(modality, ds, index=index)
    lo = -(2 ** (ds.BitsStored - 1)) if ds.PixelRepresentation else 0
    hi = lo + (2 ** ds.BitsStored - 1)
    low = lo * ds.RescaleSlope + ds.RescaleIntercept
    high = hi * ds.RescaleSlope + ds.RescaleIntercept
    unit = (output - low) / (high - low)
    if ds.PhotometricInterpretation == "MONOCHROME1":
        unit = 1 - unit
    return np.floor(unit * 255 + 0.5).astype(np.uint8), modality


def compare(tmp, label, ds, index):
    src, dest = tmp / f"{label}.dcm", tmp / label
    src.write_bytes(serialize(ds))
    run("render", src, dest, "--preset", index, "--at", "0,0", "--at", f"{ds.Columns-1},{ds.Rows-1}")
    fresh = pydicom.dcmread(src)
    expected, mod = oracle(fresh, index)
    with Image.open(dest / "image.png") as image:
        actual = np.asarray(image).copy()
        assert image.mode == "L"
    diff = np.abs(expected.astype(int) - actual.astype(int))
    assert not np.any(diff), (label, diff.max(), np.unique(diff, return_counts=True))
    for t in rows(dest / "trace.csv"):
        x, y = int(t["x"]), int(t["y"])
        assert float(t["modality"]) == mod[y, x] and int(t["gray8"]) == actual[y, x]
        assert int(t["stored"]) == fresh.pixel_array[y, x]
    report = json.loads((dest / "report.json").read_text())
    assert report["input_sha256"] == hashlib.sha256(src.read_bytes()).hexdigest()
    for name, checksum in report["files"].items():
        assert checksum == hashlib.sha256((dest / name).read_bytes()).hexdigest()
    ramp = rows(dest / "ramp.csv")
    with Image.open(dest / "ramp.png") as image:
        expected_band = np.tile([int(row["gray8"]) for row in ramp], (32, 1))
        assert np.array_equal(np.asarray(image), expected_band)
    print(f"{label}: {actual.size} PNG pixels vs pydicom, max delta {diff.max()}, {len(ramp)} ramp codes")


def verify():
    print(f"Python {platform.python_version()}, numpy {np.__version__}, pydicom {pydicom.__version__}, Pillow {PIL.__version__}")
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp)
        sample = tmp / "sample.dcm"
        run("sample", sample)
        assert sample.read_bytes() == (ROOT / "examples/phantom.dcm").read_bytes()
        run("sample", sample, success=False, contains="File exists")
        for name, fn, idx, photo in [
            ("default", "LINEAR", 0, "MONOCHROME2"), ("threshold", "LINEAR", 1, "MONOCHROME1"),
            ("fractional", "LINEAR_EXACT", 2, "MONOCHROME2"), ("sigmoid", "SIGMOID", 2, "MONOCHROME1")]:
            ds = phantom()
            ds.VOILUTFunction = fn
            ds.PhotometricInterpretation = photo
            compare(tmp, name, ds, idx)
        odd = phantom()
        odd.Rows, odd.Columns = 1, 5
        odd.BitsAllocated, odd.BitsStored, odd.HighBit, odd.PixelRepresentation = 8, 8, 7, 0
        odd.PixelData = bytes([0, 128, 255, 32, 16])
        odd.RescaleSlope, odd.RescaleIntercept = -1, 0
        odd.WindowCenter, odd.WindowWidth = -128, 256
        odd.file_meta.TransferSyntaxUID = ImplicitVRLittleEndian
        compare(tmp, "odd_unsigned_negative_slope", odd, 0)
        tied = phantom()
        tied.Rows, tied.Columns = 1, 2
        tied.PixelData = bytes.fromhex("fe0ffe0f")
        tied.RescaleSlope, tied.RescaleIntercept = 1, 0
        for polarity, answers in (("MONOCHROME1", (212, 213, 213)), ("MONOCHROME2", (43, 43, 42))):
            tied.PhotometricInterpretation = polarity
            tie_source = tmp / "tie.dcm"
            tie_source.write_bytes(serialize(tied))
            for i, (center, answer) in enumerate(zip(("-0.500000000001", "-0.5", "-0.499999999999"), answers)):
                target = tmp / f"{polarity}-{i}"
                run("render", tie_source, target, "--window", center, "4", "--compare-preset", 0)
                with Image.open(target / "image.png") as im:
                    assert im.getpixel((0, 0)) == answer
                ledger = rows(target / "comparison.csv")
                assert len(ledger) == 1 and int(ledger[0]["pixel_count"]) == 2
                assert int(ledger[0]["selected"]) == answer
        print("Half-gray boundary and both adjacent decimals: six reopened PNGs and comparison ledgers passed.")
        cases = [
            (["--preset", "-1"], "preset index"),
            (["--window", "0", "0.5"], "LINEAR requires"),
            (["--window", "0", "0", "--function", "SIGMOID"], "requires width"),
            (["--at", "256,0"], "outside"),
        ]
        for args, reason in cases:
            run("render", sample, tmp / "error", *args, success=False, contains=reason)
            assert not (tmp / "error").exists()
        malformed = phantom()
        malformed.PixelData = malformed.PixelData[:-2]
        bad = tmp / "bad.dcm"
        bad.write_bytes(serialize(malformed))
        run("render", bad, tmp / "error", success=False, contains="Pixel Data length")
        bad.write_bytes(b"synthetic non-dicom")
        run("render", bad, tmp / "error", success=False, contains="DICOM")
        run("render", sample, tmp / "default", success=False, contains="already exists")
        assert not (tmp / "error").exists()
        unwindowed = phantom()
        del unwindowed.WindowCenter
        del unwindowed.WindowWidth
        bad.write_bytes(serialize(unwindowed))
        run("render", bad, tmp / "error", success=False, contains="missing or unpaired")
        run("render", bad, tmp / "manual", "--window", "0.5", "1")
        print("9 error and preservation cases; missing-window recovery with explicit override: pass")
    print("PASS")

if __name__ == "__main__":
    verify()
