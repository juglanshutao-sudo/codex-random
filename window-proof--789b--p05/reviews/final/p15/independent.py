"""Recheck real PNGs and preset ledgers from the Window Proof project root."""

import csv
import hashlib
import subprocess
import sys
import tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path.cwd()
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
import bootstrap  # Use the same local pydicom discovery as the public CLI.
import pydicom
from phantom import phantom, serialize


def render(source, destination, *args):
    subprocess.run(
        ["bash", str(ROOT / "run.sh"), "render", str(source), str(destination), *args],
        check=True, stdout=subprocess.DEVNULL,
    )


def quantize(x, center, width, invert):
    """PS3.3 C.11.2 LINEAR, including exact bounds and half-up quantization."""
    center, width = Fraction(center), Fraction(width)
    lower = center - Fraction(1, 2) - (width - 1) / 2
    upper = center - Fraction(1, 2) + (width - 1) / 2
    if x <= lower:
        unit = Fraction(0)
    elif x > upper:
        unit = Fraction(1)
    else:
        unit = (x - lower) / (upper - lower)
    display = 255 * (1 - unit if invert else unit) + Fraction(1, 2)
    return display.numerator // display.denominator


def read_png(path):
    with Image.open(path) as image:
        assert image.mode == "L"
        return np.array(image)


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def negative_half_gray(work):
    centers = ["-0.500000000001", "-0.5", "-0.499999999999"]
    for polarity in ("MONOCHROME1", "MONOCHROME2"):
        ds = phantom()
        ds.Rows, ds.Columns = 1, 2
        ds.PixelData = bytes.fromhex("fe0ffe0f")
        ds.RescaleSlope, ds.RescaleIntercept = 1, 0
        ds.PhotometricInterpretation = polarity
        source = work / (polarity + ".dcm")
        source.write_bytes(serialize(ds))
        expected_values = []
        for index, center in enumerate(centers):
            destination = work / (polarity + str(index))
            render(source, destination, "--window", center, "4", "--at", "0,0")
            expected = quantize(-2, center, "4", polarity == "MONOCHROME1")
            assert read_png(destination / "image.png").tolist() == [[expected, expected]]
            assert int(read_csv(destination / "trace.csv")[0]["gray8"]) == expected
            expected_values.append(expected)
        print(polarity, expected_values)


def compare_presets(work):
    source = ROOT / "examples/phantom.dcm"
    ds = pydicom.dcmread(source)
    destination, alternative = work / "presets", work / "alternative"
    render(source, destination, "--preset", "0", "--compare-preset", "2")
    render(source, alternative, "--preset", "2")
    stored = ds.pixel_array
    counts = Counter(stored.ravel().tolist())
    first = read_png(destination / "image.png")
    second = read_png(alternative / "image.png")
    rows = read_csv(destination / "comparison.csv")
    assert {int(row["stored"]) for row in rows} == set(counts)
    assert len(rows) == len(counts)
    assert sum(int(row["pixel_count"]) for row in rows) == stored.size
    slope, intercept = Fraction(str(ds.RescaleSlope)), Fraction(str(ds.RescaleIntercept))
    for row in rows:
        raw = int(row["stored"])
        modality = raw * slope + intercept
        selected, other = (
            quantize(modality, str(ds.WindowCenter[k]), str(ds.WindowWidth[k]), False)
            for k in (0, 2)
        )
        expected = (counts[raw], selected, other, other - selected)
        assert tuple(int(row[k]) for k in ("pixel_count", "selected", "alternative", "delta")) == expected
        mask = stored == raw
        assert np.all(first[mask] == selected) and np.all(second[mask] == other)
    comparison = (destination / "comparison.csv").read_bytes()
    assert comparison == (ROOT / "evidence/v3/comparison.csv").read_bytes()
    print("preset 0 vs 2", len(rows), "stored codes", stored.size, "pixels",
          np.count_nonzero(first != second), "changed, SHA256", hashlib.sha256(comparison).hexdigest())


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="p05-independent-") as tmp:
        negative_half_gray(Path(tmp))
        compare_presets(Path(tmp))
