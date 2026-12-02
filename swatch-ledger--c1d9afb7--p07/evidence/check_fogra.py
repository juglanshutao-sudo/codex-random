"""Compare the official file's full CLI output with LittleCMS's independent IT8 reader."""
import argparse
import csv
import ctypes as ct
from ctypes.util import find_library
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE_SHA256 = "b615b1d5ff43e123e71c212467ce44ff83975cf5f87175a544c62766544de350"


def read_lcms(path):
    lib = ct.CDLL(find_library("lcms2") or "liblcms2.so.2")
    def bind(name, result, *params):
        function = getattr(lib, name)
        function.argtypes, function.restype = params, result
        return function
    ptr, string, integer = ct.c_void_p, ct.c_char_p, ct.c_int
    load = bind("cmsIT8LoadFromFile", ptr, ptr, string)
    free = bind("cmsIT8Free", None, ptr)
    get = bind("cmsIT8GetProperty", string, ptr, string)
    field = bind("cmsIT8FindDataFormat", integer, ptr, string)
    cell = bind("cmsIT8GetDataRowCol", string, ptr, integer, integer)
    handle = load(None, os.fsencode(path))
    if not handle:
        raise ValueError("LittleCMS could not open source")
    try:
        print("LittleCMS encoded version:", bind("cmsGetEncodedCMMversion", integer)())
        print("LittleCMS instrumentation:", get(handle, b"INSTRUMENTATION").decode())
        columns = [field(handle, key) for key in (b"SAMPLE_ID", b"LAB_L", b"LAB_A", b"LAB_B")]
        assert all(index >= 0 for index in columns)
        return [[cell(handle, row, index).decode() for index in columns]
                for row in range(int(get(handle, b"NUMBER_OF_SETS")))]
    finally:
        free(handle)


def check(source):
    fingerprint = hashlib.sha256(source.read_bytes()).hexdigest()
    assert fingerprint == SOURCE_SHA256, "use original ICC registration download"
    expected = read_lcms(source)
    assert len(expected) == 1485
    print("Official file SHA-256:", fingerprint)
    with tempfile.TemporaryDirectory() as tmp:
        measured = Path(tmp) / "lcms-reversed.csv"
        out = Path(tmp) / "report"
        with measured.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(["patch_id", "L", "a", "b", "illuminant", "observer", "geometry", "backing", "polarization"])
            for row in reversed(expected):
                writer.writerow([*row, "D50", "2", "45/0", "white", "none"])
        subprocess.run([sys.executable, "-B", str(ROOT / "swatch.py"), str(source),
                        str(measured), "--tolerance", "0", "--out", str(out)],
                       capture_output=True, text=True, check=True)
        report = json.loads((out / "report.json").read_text())
        with (out / "patches.csv").open(newline="") as stream:
            csv_rows = list(csv.DictReader(stream))
        assert report["sources"]["reference"]["sha256"] == fingerprint
        assert report["summary"]["counts"] == {"PASS": 1485, "FAIL": 0, "MISSING": 0, "EXTRA": 0}
        assert len(csv_rows) == len(report["patches"]) == len(expected)
        for csv_row, json_row, (patch, *lab) in zip(csv_rows, report["patches"], expected):
            assert csv_row["patch_id"] == json_row["patch_id"] == patch
            assert [json_row[f"reference_{axis}"] for axis in "Lab"] == list(map(float, lab))
            assert float(csv_row["delta_e_00"]) == json_row["delta_e_00"] == 0
        print("1485/1485 IDs and Lab triples matched LittleCMS; report.json and patches.csv reopened.")
        print("Tolerance 0; matched 1485, max delta E00 0, missing 0, extra 0. Reversed measurement order.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("official_file", type=Path)
    check(parser.parse_args().official_file)
