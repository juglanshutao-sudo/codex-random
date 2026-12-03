"""Exact spatial MOC algebra on half-open, depth-29 NESTED pixel ranges."""
import argparse
from collections import defaultdict
from hashlib import sha256
from heapq import merge
import json
import math
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

DEPTH = 29
SKY = 12 << (2 * DEPTH)
OPS = ("intersection", "union", "difference")


def depth(value):
    if type(value) is not int or not 0 <= value <= DEPTH:
        raise ValueError(f"invalid spatial order {value!r} (expected 0..29)")
    return value


def interval(order, first, last):
    if not 0 <= first <= last < (12 << (2 * order)):
        raise ValueError(f"pixel range outside order {order}: {first}-{last}")
    shift = 2 * (DEPTH - order)
    return first << shift, (last + 1) << shift


def normalize(sorted_spans):
    result = []
    for lo, hi in sorted_spans:
        if result and lo <= result[-1][1]:
            result[-1] = (result[-1][0], max(hi, result[-1][1]))
        else:
            result.append((lo, hi))
    return result


def parse_ascii(data):
    source = data.decode("ascii").strip()
    if source.startswith("s"):
        source = source[1:].lstrip()
    spans = []
    orders = set()
    actual = set()
    order = None
    pixels = 0
    if not source:
        raise ValueError("empty text; use 0/ for an empty spatial MOC")
    for token in source.split():
        if "/" in token:
            prefix, token = token.split("/", 1)
            if not re.fullmatch("[0-9]+", prefix):
                raise ValueError(f"expected spatial order, got {prefix!r}")
            order = depth(int(prefix))
            orders.add(order)
            if not token:
                continue
        match = re.fullmatch(r"([0-9]+)(?:-([0-9]+))?", token)
        if not match or order is None:
            raise ValueError(f"invalid spatial MOC token {token!r}")
        first = int(match[1])
        last = int(match[2] or match[1])
        spans.append(interval(order, first, last))
        actual.add(order)
        pixels += last - first + 1
    return spans, max(orders), sorted(actual), pixels, "ASCII"


def fits_module():
    try:
        from astropy.io import fits
    except ImportError as exc:
        raise ValueError("FITS requires astropy; install requirements-fits.txt") from exc
    return fits


def read_range_endpoints(values, nominal, null):
    if len(values) % 2:
        raise ValueError("RANGE requires an even number of endpoint rows")
    step = 1 << (2 * (DEPTH - nominal))
    spans = []
    previous_end = 0
    for i in range(0, len(values), 2):
        lo, hi = int(values[i]), int(values[i+1])
        label = f"RANGE rows {i+1}-{i+2}"
        if null in (lo, hi):
            raise ValueError(f"{label}: null endpoint")
        if not 0 <= lo < hi <= SKY:
            raise ValueError(f"{label}: expected 0 <= lower < upper <= {SKY}")
        if lo < previous_end:
            raise ValueError(f"{label}: ranges overlap or are out of order")
        if lo % step or hi % step:
            raise ValueError(f"{label}: endpoint finer than declared order {nominal}")
        spans.append((lo, hi))
        previous_end = hi
    return spans


def parse_fits(data):
    from io import BytesIO
    fits = fits_module()
    with fits.open(BytesIO(data), memmap=False) as hdus:
        tables = [h for h in hdus if isinstance(h, fits.BinTableHDU)]
        if len(tables) != 1:
            raise ValueError("expected exactly one BINTABLE")
        table = tables[0]
        h = table.header
        version = h.get("MOCVERS", "1.1")
        if version not in ("1.0", "1.1", "2.0"):
            raise ValueError(f"unknown MOCVERS {version!r}")
        if h.get("MOCDIM", "SPACE" if version != "2.0" else None) != "SPACE":
            raise ValueError("expected MOCDIM=SPACE")
        encoding = h.get("ORDERING")
        if encoding not in ("RANGE", "NUNIQ"):
            raise ValueError(f"expected ORDERING=NUNIQ or RANGE, got {encoding!r}")
        if encoding == "RANGE" and version != "2.0":
            raise ValueError("RANGE requires MOCVERS=2.0")
        if h.get("COORDSYS") != "C" or h.get("PIXTYPE", "HEALPIX") != "HEALPIX":
            raise ValueError("expected celestial ICRS HEALPIX (COORDSYS=C)")
        if h.get("TFIELDS") != 1:
            raise ValueError(f"expected a single {encoding} column")
        if encoding == "NUNIQ" and h.get("TTYPE1") != "UNIQ":
            raise ValueError("expected column UNIQ")
        if encoding == "RANGE" and h.get("TFORM1") not in ("K", "1K"):
            raise ValueError("RANGE endpoints must be scalar signed 64-bit integers")
        if h.get("TFORM1") not in ("J", "1J", "K", "1K"):
            raise ValueError("UNIQ must be scalar signed 32/64-bit integers")
        if h.get("TSCAL1", 1) != 1 or h.get("TZERO1", 0) != 0 or "TDIM1" in h:
            raise ValueError(f"scaled or array-valued {encoding} is unsupported")
        nominal = depth(h.get("MOCORD_S") if version == "2.0" else h.get("MOCORDER"))
        for key in ("MOCORD_S", "MOCORDER"):
            if key in h and depth(h[key]) != nominal:
                raise ValueError("conflicting resolution declarations")
        for hdu in hdus:
            if hdu.verify_checksum() == 0 or hdu.verify_datasum() == 0:
                raise ValueError("invalid FITS checksum")
        if encoding == "RANGE":
            spans = read_range_endpoints(table.data.field(0), nominal, h.get("TNULL1"))
            return spans, nominal, None, None, "FITS/RANGE"
        spans = []
        actual = set()
        for row, raw in enumerate(table.data["UNIQ"], 1):
            uniq = int(raw)
            if uniq < 4 or uniq >= 4**31 or h.get("TNULL1") == uniq:
                raise ValueError(f"invalid UNIQ at row {row}: {uniq}")
            order = (uniq.bit_length() - 3) // 2
            if order > nominal:
                raise ValueError(f"row {row} exceeds declared order {nominal}")
            pixel = uniq - (4 << (2 * order))
            spans.append(interval(order, pixel, pixel))
            actual.add(order)
    return spans, nominal, sorted(actual), len(spans), "FITS/NUNIQ"


def load(path):
    data = path.read_bytes()
    is_fits = data.startswith(b"SIMPLE  =") or path.suffix.lower() in (".fits", ".fit")
    try:
        spans, order, actual, pixels, fmt = (parse_fits if is_fits else parse_ascii)(data)
    except (ValueError, OSError, TypeError, KeyError, IndexError) as exc:
        raise ValueError(f"{path}: {exc}") from exc
    normalized = normalize(spans if fmt == "FITS/RANGE" else sorted(spans))
    return normalized, {
        "file": path.name, "sha256": sha256(data).hexdigest(), "format": fmt,
        "nominal_order": order, "occupied_input_orders": actual,
        "input_cell_mentions": str(pixels) if pixels is not None else None,
        **({"input_range_pairs": len(spans)} if fmt == "FITS/RANGE" else {}),
        "normalized_range_count": len(normalized),
        "redundant_depth29_pixels": str(measure(spans) - measure(normalized)),
    }


def intersection(a, b):
    i = j = 0
    result = []
    while i < len(a) and j < len(b):
        left, right = a[i], b[j]
        lo, hi = max(left[0], right[0]), min(left[1], right[1])
        if lo < hi:
            result.append((lo, hi))
        if left[1] <= right[1]:
            i += 1
        if right[1] <= left[1]:
            j += 1
    return result


def difference(a, b):
    result = []
    j = 0
    for lo, hi in a:
        while j < len(b) and b[j][1] <= lo:
            j += 1
        while j < len(b) and b[j][0] < hi:
            if lo < b[j][0]:
                result.append((lo, b[j][0]))
            lo = max(lo, b[j][1])
            if lo >= hi:
                break
            j += 1
        if lo < hi:
            result.append((lo, hi))
    return result


def calculate(op, a, b):
    if op == "union":
        return normalize(merge(a, b))
    if op == "difference":
        return difference(a, b)
    if op == "intersection":
        return intersection(a, b)
    raise ValueError(f"unknown operation {op}")


def cells(spans):
    """At each left endpoint emit the largest aligned in-range four-power."""
    grouped = defaultdict(list)
    for lo, hi in spans:
        while lo < hi:
            fits = ((hi - lo).bit_length() - 1) // 2
            aligned = ((lo & -lo).bit_length() - 1) // 2 if lo else DEPTH
            levels = min(DEPTH, aligned, fits)
            order = DEPTH - levels
            grouped[order].append(lo >> (2 * levels))
            lo += 1 << (2 * levels)
    return grouped


def ascii_output(grouped, nominal):
    lines = []
    for order, values in sorted(grouped.items()):
        runs = normalize((n, n + 1) for n in values)
        parts = [str(lo) if hi == lo + 1 else f"{lo}-{hi-1}" for lo, hi in runs]
        lines.append(f"{order}/" + " ".join(parts))
    if nominal not in grouped:
        lines.append(f"{nominal}/")
    return "\n".join(lines) + "\n"


def fits_output(path, grouped, nominal, *, ranges=None):
    fits = fits_module()
    if ranges is None:
        values = [i + (4 << (2 * d)) for d in sorted(grouped) for i in grouped[d]]
        encoding, column_name = "NUNIQ", "UNIQ"
    else:
        values = [endpoint for span in ranges for endpoint in span]
        encoding = column_name = "RANGE"
    column = fits.Column(name=column_name, format="K", array=values)
    table = fits.BinTableHDU.from_columns([column])
    table.header.update(MOCVERS="2.0", MOCDIM="SPACE", ORDERING=encoding,
                        COORDSYS="C", MOCORD_S=nominal)
    table.writeto(path)


def measure(spans):
    return sum(hi - lo for lo, hi in spans)


def area(count):
    fraction = count / SKY
    return {"depth29_pixels": str(count), "sky_fraction": fraction,
            "square_degrees": fraction * (129600 / math.pi)}


def publish(stage, out):
    """Atomically install a complete directory only if its name is unused."""
    if os.name == "nt":
        # Windows rename fails whenever the destination already exists.
        stage.rename(out)
        return
    import ctypes
    libc = ctypes.CDLL(None, use_errno=True)
    src, dst = os.fsencode(stage), os.fsencode(out)
    if sys.platform.startswith("linux") and hasattr(libc, "renameat2"):
        # AT_FDCWD = -100, RENAME_NOREPLACE = 1.
        result = libc.renameat2(-100, src, -100, dst, 1)
    elif sys.platform == "darwin" and hasattr(libc, "renamex_np"):
        # RENAME_EXCL = 4.
        result = libc.renamex_np(src, dst, 4)
    else:
        raise OSError("platform lacks atomic no-replace directory rename")
    if result != 0:
        err = ctypes.get_errno()
        raise OSError(err, os.strerror(err), str(out))


def deliver(a_path, b_path, op, out, fmt, fits_encoding="nuniq"):
    if fits_encoding == "range" and fmt == "ascii":
        raise ValueError("--fits-encoding range requires --format fits or both")
    if out.exists():
        raise ValueError(f"output already exists: {out}")
    a, meta_a = load(a_path)
    b, meta_b = load(b_path)
    nominal = max(meta_a["nominal_order"], meta_b["nominal_order"])
    result = calculate(op, a, b)
    common = measure(result if op == "intersection" else intersection(a, b))
    a_size, b_size = measure(a), measure(b)
    grouped = cells(result)
    report = {"operation": op, "inputs": {"A": meta_a, "B": meta_b},
              "depth29_full_sky_pixels": str(SKY), "nominal_output_order": nominal,
              "output_cell_count": sum(map(len, grouped.values())),
              "output_range_count": len(result),
              "areas": {k: area(n) for k, n in (
                  ("A", a_size), ("B", b_size), ("intersection", common),
                  ("A_minus_B", a_size-common), ("B_minus_A", b_size-common),
                  ("union", a_size+b_size-common), ("output", measure(result)))}}
    out.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".moc-", dir=out.parent))
    try:
        if fmt in ("ascii", "both"):
            (stage/"footprint.moc").write_text(ascii_output(grouped, nominal), encoding="ascii")
        if fmt in ("fits", "both"):
            fits_output(stage/"footprint.fits", grouped, nominal,
                        ranges=result if fits_encoding == "range" else None)
            report["fits_encoding"] = fits_encoding.upper()
        (stage/"report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        publish(stage, out)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return report


def main():
    parser = argparse.ArgumentParser(description="Combine two ICRS spatial MOC footprints.")
    parser.add_argument("operation", choices=OPS, help="difference means A minus B")
    parser.add_argument("A", type=Path)
    parser.add_argument("B", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="new result directory")
    parser.add_argument("--format", choices=("ascii", "fits", "both"), default="ascii")
    parser.add_argument("--fits-encoding", choices=("nuniq", "range"), default="nuniq",
                        help="FITS output packaging (default: nuniq)")
    args = parser.parse_args()
    try:
        report = deliver(args.A, args.B, args.operation, args.out, args.format, args.fits_encoding)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")
    result = report["areas"]["output"]
    print(f"{args.operation}: {result['square_degrees']:.9g} deg² "
          f"({result['sky_fraction']:.9g} of the sky); {args.out}")


if __name__ == "__main__":
    main()
