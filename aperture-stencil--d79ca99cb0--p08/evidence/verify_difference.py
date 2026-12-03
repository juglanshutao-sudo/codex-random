"""Rebuild the comparison and verify all pixels via the independent CFITSIO reader."""
import csv
import ctypes as c
from ctypes.util import find_library
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def read_fits(path):
    name = find_library("cfitsio")
    if not name:
        raise SystemExit("This independent verification requires libcfitsio.")
    lib = c.CDLL(name)
    status = c.c_int()
    ptr = c.c_void_p()
    lib.ffopen(c.byref(ptr), c.c_char_p(bytes(path)), 0, c.byref(status))
    if status.value:
        raise ValueError(f"CFITSIO open status {status.value}")
    try:
        dims = (c.c_long * 2)()
        lib.ffgisz(ptr, 2, dims, c.byref(status))
        n = dims[0] * dims[1]
        pixels = (c.c_ubyte * n)()
        anynull = c.c_int()
        lib.ffgpvb(ptr, c.c_long(1), c.c_longlong(1), c.c_longlong(n), c.c_ubyte(0), pixels,
                   c.byref(anynull), c.byref(status))
        if status.value or anynull.value:
            raise ValueError(f"CFITSIO read status {status.value}, nulls {anynull.value}")
        return tuple(dims), bytes(pixels)
    finally:
        lib.ffclos(ptr, c.byref(status))


def cli(*args):
    return subprocess.run([sys.executable, "-B", "stencil.py", *map(str, args)], cwd=ROOT,
                          check=True, capture_output=True, text=True).stdout


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        original = ROOT / "examples/edition"
        revised = Path(temp) / "revised"
        diff = Path(temp) / "changes"
        print(cli("compile", "examples/field-revised.reg", "--width", 28, "--height", 20, "--output", revised).strip())
        report = json.loads(cli("compare", original, revised, "--output", diff))
        for name in ("changes.fits", "spans.csv", "comparison.json"):
            require((diff / name).read_bytes() == (ROOT / "examples/difference" / name).read_bytes(), name)
        sources = [read_fits(p) for p in (original / "mask.fits", revised / "mask.fits", diff / "changes.fits")]
        require(all(dims == (28, 20) for dims, data in sources), "FITS dimensions")
        before, after, delta = [data for _, data in sources]
        old = {i for i, value in enumerate(before) if value}
        new = {i for i, value in enumerate(after) if value}
        added, removed = new - old, old - new
        require(added == {i for i, v in enumerate(delta) if v == 1}, "added FITS pixels")
        require(removed == {i for i, v in enumerate(delta) if v == 2}, "removed FITS pixels")
        require(all(value in (0, 1, 2) for value in delta), "unexpected FITS code")
        recovered = {"added": set(), "removed": set()}
        with (diff / "spans.csv").open(newline="") as f:
            rows = list(csv.DictReader(f))
        for row in rows:
            y, left, right = (int(row[k]) for k in ("y", "x_first", "x_last"))
            require(1 <= y <= 20 and 1 <= left <= right <= 28, "invalid CSV span")
            coords = {28 * (y - 1) + x - 1 for x in range(left, right + 1)}
            pixels = recovered[row["change"]]
            require(not coords & pixels, "duplicate CSV span")
            pixels.update(coords)
        require(recovered == {"added": added, "removed": removed}, "CSV difference")
        print(f"CFITSIO: 3 arrays at 28x20; selected {len(old)} -> {len(new)}, common {len(old & new)}, "
              f"added {len(added)}, removed {len(removed)}.")
        print(f"All 560 change codes and {len(rows)} inclusive CSV spans match set arithmetic.")
        print("changes.fits, spans.csv, comparison.json: byte-identical to archived sample.")
        for key in ("added", "removed"):
            point = report[key]["first"]
            print(f"First {key}: {point}")
            print("before", cli("probe", original, point["x"], point["y"]).strip())
            print("after ", cli("probe", revised, point["x"], point["y"]).strip())
