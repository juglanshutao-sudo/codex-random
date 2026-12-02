"""Trace a synthetic DICOM's 8-bit grayscale display transfer."""
import argparse
import csv
from fractions import Fraction
from hashlib import sha256
from math import lcm
from io import BytesIO
import json
from pathlib import Path
import tempfile
import numpy as np
from PIL import Image
import pydicom
from pydicom.multival import MultiValue
from pydicom.uid import ExplicitVRLittleEndian, ImplicitVRLittleEndian
from pipeline import unpack, window, quantize

TAGS = """SamplesPerPixel PhotometricInterpretation BitsAllocated BitsStored HighBit
PixelRepresentation Rows Columns NumberOfFrames RescaleSlope RescaleIntercept
VOILUTFunction WindowCenter WindowWidth PixelData ModalityLUTSequence VOILUTSequence
PresentationLUTSequence PresentationLUTShape SharedFunctionalGroupsSequence
PerFrameFunctionalGroupsSequence PixelPaddingValue PixelPaddingRangeLimit""".split()
MAX_PIXELS = 4_194_304


def numbers(ds, name):
    item = ds.get(name)
    if item is None:
        return []
    return list(map(float, item if isinstance(item, MultiValue) else [item]))


def decode(payload):
    ds = pydicom.dcmread(BytesIO(payload), specific_tags=TAGS)
    ts = ds.file_meta.get("TransferSyntaxUID")
    if ts not in (ImplicitVRLittleEndian, ExplicitVRLittleEndian):
        raise ValueError("only native implicit/explicit VR Little Endian is supported")
    unsupported = [tag for tag in ("ModalityLUTSequence", "PresentationLUTSequence",
                   "PresentationLUTShape", "SharedFunctionalGroupsSequence",
                   "PerFrameFunctionalGroupsSequence") if tag in ds]
    if unsupported:
        raise ValueError("unsupported transform: " + ", ".join(unsupported))
    if int(ds.get("NumberOfFrames", 1)) != 1 or ds.SamplesPerPixel != 1:
        raise ValueError("expected one monochrome frame and one sample per pixel")
    if ds.PhotometricInterpretation not in {"MONOCHROME1", "MONOCHROME2"}:
        raise ValueError("expected MONOCHROME1 or MONOCHROME2")
    bits, alloc = ds.BitsStored, ds.BitsAllocated
    if alloc not in (8, 16) or not 1 <= bits <= alloc or ds.HighBit != bits - 1:
        raise ValueError("unsupported bit packing (expected right-justified 8/16-bit words)")
    if ds.PixelRepresentation not in (0, 1):
        raise ValueError("invalid Pixel Representation")
    n = ds.Rows * ds.Columns
    if not n or n > MAX_PIXELS:
        raise ValueError("unexpected frame dimensions (max 4,194,304 pixels)")
    size = n * (alloc // 8)
    data = ds.PixelData
    if len(data) != size + size % 2:
        raise ValueError("Pixel Data length does not match the declared frame and padding")
    words = np.frombuffer(data, count=n, dtype="<u2" if alloc == 16 else "u1").reshape(ds.Rows, ds.Columns)
    stored = unpack(words, bits, bool(ds.PixelRepresentation))
    if ("RescaleSlope" in ds) != ("RescaleIntercept" in ds):
        raise ValueError("Rescale Slope and Intercept must appear together")
    slope, intercept = float(ds.get("RescaleSlope", 1)), float(ds.get("RescaleIntercept", 0))
    if not np.isfinite([slope, intercept]).all() or slope == 0:
        raise ValueError("invalid rescale parameters")
    return ds, words, stored, slope, intercept


def choose(ds, args):
    centers, widths = numbers(ds, "WindowCenter"), numbers(ds, "WindowWidth")
    if args.window is not None:
        c, w = map(float, args.window)
        source = "override"
    else:
        idx = args.preset if args.preset is not None else 0
        if not centers or len(centers) != len(widths):
            raise ValueError("missing or unpaired windows; supply --window CENTER WIDTH (VOI LUT tables unsupported)")
        if not 0 <= idx < len(centers):
            raise ValueError(f"preset index outside 0..{len(centers)-1}")
        c, w, source = centers[idx], widths[idx], f"preset[{idx}]"
    return c, w, args.function or ds.get("VOILUTFunction", "LINEAR"), source


def write_csv(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def trace_positions(options, rows, cols):
    if not options:
        return [(0, 0), (cols // 2, rows // 2), (cols - 1, rows - 1)]
    points = []
    for opt in options:
        try:
            x, y = map(int, opt.split(","))
        except ValueError:
            raise ValueError("use --at X,Y (zero-based column,row)") from None
        if not (0 <= x < cols and 0 <= y < rows):
            raise ValueError(f"point {x},{y} outside {cols} x {rows}")
        points.append((x, y))
    return points


def modality_values(stored, slope, intercept):
    with np.errstate(over="ignore"):
        result = stored * slope + intercept
    if not np.isfinite(result).all():
        raise ValueError("non-finite modality values")
    return result


def stored_lut(ds, domain, fn, c, w, tokens, invert):
    """Map each possible stored word once; linear windows have rational boundaries."""
    if fn == "SIGMOID":
        values = modality_values(domain, float(ds.get("RescaleSlope", 1)), float(ds.get("RescaleIntercept", 0)))
        return quantize(window(values, c, w, fn), invert)
    center, width = (Fraction(str(x)) for x in tokens)
    slope = Fraction(str(ds.get("RescaleSlope", 1)))
    intercept = Fraction(str(ds.get("RescaleIntercept", 0)))
    if fn == "LINEAR":
        center -= Fraction(1, 2)
        width -= 1
    if not width:
        return np.fromiter((255 * ((int(x)*slope + intercept > center) != invert) for x in domain),
                           dtype=np.uint8, count=len(domain))
    gain = slope / width
    offset = (intercept - center) / width + Fraction(1, 2)
    if invert:
        gain, offset = -gain, 1 - offset
    den = lcm(gain.denominator, offset.denominator)
    g, b = int(gain * den), int(offset * den)
    return np.fromiter((min(255, max(0, (510*(g*int(x) + b) + den) // (2*den))) for x in domain),
                       dtype=np.uint8, count=len(domain))


def preset_tokens(ds, index):
    def value(name):
        v = ds.get(name)
        return v[index] if isinstance(v, MultiValue) else v
    return value("WindowCenter"), value("WindowWidth")


def generate(payload, args, out):
    ds, words, stored, slope, intercept = decode(payload)
    c, w, fn, source = choose(ds, args)
    points = trace_positions(args.at, ds.Rows, ds.Columns)
    modality = modality_values(stored, slope, intercept)
    unit = window(modality, c, w, fn)
    invert = ds.PhotometricInterpretation == "MONOCHROME1"
    low = -(1 << (ds.BitsStored - 1)) if ds.PixelRepresentation else 0
    high = low + (1 << ds.BitsStored) - 1
    domain = np.arange(low, high + 1)
    selected = args.window if args.window is not None else preset_tokens(ds, args.preset or 0)
    lut = stored_lut(ds, domain, fn, c, w, selected, invert)
    pixels = lut[stored - low]
    if args.compare_preset is not None:
        idx = args.compare_preset
        if idx < 0 or idx >= min(len(numbers(ds, "WindowCenter")), len(numbers(ds, "WindowWidth"))):
            raise ValueError("comparison preset index outside available paired windows")
        tokens = preset_tokens(ds, idx)
        center2, width2 = map(float, tokens)
        window(np.array([0.]), center2, width2, fn)
        other = stored_lut(ds, domain, fn, center2, width2, tokens, invert)
        counts = np.bincount((stored - low).ravel(), minlength=len(domain))
        write_csv(out / "comparison.csv", ("stored", "pixel_count", "selected", "alternative", "delta"),
                  ((int(domain[k]), int(counts[k]), int(lut[k]), int(other[k]), int(other[k])-int(lut[k]))
                   for k in np.flatnonzero(counts)))

    Image.fromarray(pixels).save(out / "image.png")

    pad = ds.get("PixelPaddingValue")
    pad_end = ds.get("PixelPaddingRangeLimit", pad)
    if pad_end is not None and pad is None:
        raise ValueError("Pixel Padding Range Limit requires Pixel Padding Value")
    trace = []
    for x, y in points:
        sv = int(stored[y, x])
        is_pad = pad is not None and min(pad, pad_end) <= sv <= max(pad, pad_end)
        trace.append((x, y, (y * ds.Columns + x) * (ds.BitsAllocated // 8),
                      f"0x{int(words[y,x]):0{ds.BitsAllocated//4}x}", sv,
                      float(modality[y, x]), float(unit[y, x]), int(pixels[y, x]), int(is_pad)))
    write_csv(out / "trace.csv", ("x", "y", "pixel_data_byte_offset", "word_hex", "stored",
              "modality", "voi_unit", "gray8", "is_padding"), trace)
    low = -(1 << (ds.BitsStored - 1)) if ds.PixelRepresentation else 0
    high = low + (1 << ds.BitsStored) - 1
    ramp = np.rint(np.linspace(low, high, min(257, high-low+1))).astype(np.int32)
    ramp_mod = modality_values(ramp, slope, intercept)
    ramp_unit = window(ramp_mod, c, w, fn)
    gray = lut[ramp - low]
    write_csv(out / "ramp.csv", ("stored", "modality", "voi_unit", "gray8"),
              zip(ramp, ramp_mod, ramp_unit, gray))
    Image.fromarray(np.tile(gray, (32, 1))).save(out / "ramp.png")

    report = dict(schema=1, input_sha256=sha256(payload).hexdigest(),
                  transfer_syntax=str(ds.file_meta.TransferSyntaxUID), shape=[ds.Rows, ds.Columns],
                  allocated=ds.BitsAllocated, stored_bits=ds.BitsStored, signed=bool(ds.PixelRepresentation),
                  rescale=[slope, intercept], photometric=ds.PhotometricInterpretation,
                  comparison_preset=args.compare_preset, center=c, width=w, function=fn, window_source=source,
                  presets=list(map(list, zip(numbers(ds, "WindowCenter"), numbers(ds, "WindowWidth")))),
                  has_alternative_voi_lut="VOILUTSequence" in ds,
                  pad_bounds=None if pad is None else [int(pad), int(pad_end)],
                  quantization="floor(255 * post-polarity unit + 0.5)",
                  gray_range=[int(pixels.min()), int(pixels.max())],
                  files={p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(out.iterdir())})
    (out / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=Path)
    ap.add_argument("output", type=Path, help="new output directory (refuses existing destinations)")
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--preset", type=int, help="zero-based paired window index (default 0)")
    group.add_argument("--window", type=str, nargs=2, metavar=("CENTER", "WIDTH"))
    ap.add_argument("--compare-preset", type=int, help="export pixel counts and gray changes against another stored preset")
    ap.add_argument("--function", choices=["LINEAR", "LINEAR_EXACT", "SIGMOID"])
    ap.add_argument("--at", action="append", metavar="X,Y", help="trace a pixel, repeatable")
    args = ap.parse_args()
    try:
        if args.output.exists():
            raise ValueError("output path already exists")
        with args.input.open("rb") as f:
            payload = f.read(16 * 1024**2 + 1)
        if len(payload) > 16 * 1024**2:
            raise ValueError("maximum input file size is 16 MiB")
        with tempfile.TemporaryDirectory(dir=args.output.parent) as temp:
            draft = Path(temp) / "result"
            draft.mkdir()
            report = generate(payload, args, draft)
            draft.rename(args.output)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError,
            pydicom.errors.InvalidDicomError) as exc:
        ap.exit(2, f"window-proof: {exc}\n")
    print(f"{report['function']} c={report['center']} w={report['width']} → {args.output}")

if __name__ == "__main__":
    main()
