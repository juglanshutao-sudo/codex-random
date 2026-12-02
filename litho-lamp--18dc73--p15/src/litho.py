"""Calibrate a single-channel relief in millimetres and export a binary STL."""
import argparse
import csv
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re
import tempfile

import numpy as np
from PIL import Image


TOKEN = re.compile(rb"(?:[\x09-\x0d ]+|\#[^\r\n]*(?=[\r\n]|$))*([^\s#]+)")
PIXEL_LIMIT = 512 * 512
STL_RECORD = np.dtype([("normal", "<f4", 3), ("points", "<f4", (3, 3)), ("attr", "<u2")])
CLIP_COLORS = {"clipped_dark": [32, 63, 88], "in_range": [204, 211, 198],
               "clipped_bright": [227, 147, 53]}


def read_pgm(path):
    if path.stat().st_size > 4_000_000:
        raise ValueError("PGM exceeds 4 MB; resample to a printable sampling pitch")
    data = path.read_bytes()
    pos = 0

    def token():
        nonlocal pos
        m = TOKEN.match(data, pos)
        if not m:
            raise ValueError("missing PGM header or sample")
        pos = m.end()
        return m[1]

    magic = token()
    if magic not in (b"P2", b"P5"):
        raise ValueError("expected a single P2 or P5 PGM")
    w, h, maxval = (int(token()) for _ in range(3))
    if min(w, h) < 2 or w*h > PIXEL_LIMIT or not 1 <= maxval <= 65535:
        raise ValueError("PGM needs at least 2x2, at most 262144 samples, and maxval 1..65535")
    if magic == b"P5":
        if data[pos:pos+1] not in (b" ", b"\n", b"\r", b"\t", b"\f", b"\v"):
            raise ValueError("missing P5 header separator")
        expected = w*h*(1 if maxval < 256 else 2)
        # A CR separator can be followed by a real LF-valued first pixel.
        crlf_header = data[pos:pos+2] == b"\r\n" and len(data)-pos == expected+2
        pos += 2 if crlf_header else 1
        raw = data[pos:]
        if len(raw) != expected:
            raise ValueError("P5 raster length does not match declared size")
        pixels = np.frombuffer(raw, dtype="u1" if maxval < 256 else ">u2")
    else:
        pixels = np.array([int(token()) for _ in range(w*h)])
        if re.sub(rb"\#[^\r\n]*", b"", data[pos:]).strip():
            raise ValueError("unexpected data after P2 raster")
    if np.any((pixels < 0) | (pixels > maxval)):
        raise ValueError("sample exceeds PGM range")
    return pixels.reshape(h, w) / maxval


def read_curve(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != ["thickness_mm", "transmission"]:
            raise ValueError("CSV header must be thickness_mm,transmission")
        values = []
        for line, row in enumerate(reader, start=2):
            if None in row or not all(row.values()):
                raise ValueError(f"malformed CSV row {line}")
            values.append([float(row["thickness_mm"]), float(row["transmission"])])
    if len(values) < 2:
        raise ValueError("need two or more calibration rows")
    t, r = np.array(values).T
    if not np.isfinite(values).all() or np.any(t <= 0) or np.any(np.diff(t) <= 0):
        raise ValueError("thickness must be finite, positive, and strictly increasing")
    if r.max() > 1 or r.min() < 0 or np.any(np.diff(r) > 0) or r[0] == r[-1]:
        raise ValueError("transmission must lie in [0,1], never increase, and vary overall")
    return t, r


def response_at_bound(mm, thickness, response):
    """Exact decimal interpolation is only needed at the two classification thresholds."""
    pos = int(np.searchsorted(thickness, float(mm), side="left"))
    if float(mm) == thickness[pos]:
        return float(response[pos])
    left_mm, right_mm = (Fraction(str(x)) for x in thickness[pos-1:pos+1])
    left_t, right_t = (Fraction(str(x)) for x in response[pos-1:pos+1])
    fraction = (mm - left_mm) / (right_mm - left_mm)
    return float(left_t + fraction * (right_t - left_t))


def optical_map(encoded, t, r, encoding, zstep):
    target = encoded
    if encoding == "bt709":
        target = np.where(encoded < .081, encoded / 4.5, ((encoded + .099) / 1.099)**(1/.45))
    lower, upper = t[0], t[-1]
    bright, dark = r[0], r[-1]
    if zstep:
        # The CSV and layer height specify decimal millimetres. Calculate the
        # two lattice bounds exactly so an integral layer hits its measured knot.
        step = Fraction(str(zstep))
        lo = math.ceil(Fraction(str(lower)) / step) * step
        hi = math.floor(Fraction(str(upper)) / step) * step
        lower, upper = float(lo), float(hi)
        bright, dark = (response_at_bound(mm, t, r) for mm in (lo, hi)) if lo <= hi else (0, 0)
        if bright <= dark:
            raise ValueError("layer step leaves no usable brightness range within calibration")
    clipped = np.clip(target, dark, bright)
    # First exact match chooses the thin side of a flat; interpolation on
    # either side uses the two observations enclosing the target.
    right = np.searchsorted(-r, -clipped, side="left").clip(0, len(r)-1)
    left = np.maximum(right-1, 0)
    drop = r[left] - r[right]
    delta = np.divide(r[left]-clipped, drop, out=np.zeros_like(clipped), where=drop>0)
    height = np.clip(t[left] + delta*(t[right]-t[left]), lower, upper)
    if zstep:
        a = np.clip(np.floor(height/zstep) * zstep, lower, upper)
        b = np.clip(np.ceil(height/zstep) * zstep, lower, upper)
        ea = np.abs(np.interp(a, t, r)-clipped)
        eb = np.abs(np.interp(b, t, r)-clipped)
        height = np.where(ea <= eb + 1e-14, a, b)
    return target, height, np.interp(height, t, r), (dark, bright)


def surface(z, width, height):
    rows, cols = z.shape
    # Row 0 maps to +Y; when viewed down the Z axis the image is upright.
    xx, yy = np.meshgrid(np.linspace(0, width, cols), np.linspace(height, 0, rows))
    top = np.column_stack((xx.ravel(), yy.ravel(), z.ravel()))
    ix = np.arange(z.size).reshape(z.shape)
    a, b, c, d = (q.ravel() for q in (ix[:-1,:-1], ix[1:,:-1], ix[1:,1:], ix[:-1,1:]))
    rim = np.r_[ix[:,0], ix[-1,1:], ix[-2::-1,-1], ix[0,-2:0:-1]]
    floor = top[rim].copy()
    floor[:,2] = 0
    base = np.arange(len(rim)) + len(top)
    following, next_base = np.roll(rim,-1), np.roll(base,-1)
    centre = np.full(len(rim), len(top) + len(rim))
    points = np.vstack((top, floor, [width/2, height/2, 0])).astype("<f4")
    faces = np.vstack([np.column_stack(tri) for tri in (
        (a,b,c), (a,c,d), (rim,base,next_base), (rim,next_base,following), (centre,next_base,base)
    )])
    return points[faces]


def write_stl(path, triangles):
    coords = triangles.astype("f8")
    normals = np.cross(coords[:,1]-coords[:,0], coords[:,2]-coords[:,0])
    lengths = np.linalg.norm(normals, axis=1)
    if not np.isfinite(lengths).all() or np.any(lengths == 0):
        raise ValueError("geometry degenerates at STL float32 precision")
    rec = np.zeros(len(triangles), dtype=STL_RECORD)
    rec["points"] = triangles
    rec["normal"] = normals / lengths[:,None]
    with path.open("wb") as f:
        f.write(b"Litho Lamp | closed panel | units mm".ljust(80,b" "))
        f.write(len(triangles).to_bytes(4, "little"))
        rec.tofile(f)


def write_pgm(path, transmission, encoding):
    encoded = transmission
    if encoding == "bt709":
        encoded = np.where(transmission < .018, 4.5*transmission, 1.099*transmission**.45-.099)
    rows, cols = encoded.shape
    path.write_bytes(f"P5\n{cols} {rows}\n255\n".encode()+np.rint(encoded*255).clip(0,255).astype("u1").tobytes())


def build(args):
    image = read_pgm(args.image)
    t, r = read_curve(args.curve)
    height_mm = args.height_mm if args.height_mm is not None else args.width_mm * (image.shape[0]-1)/(image.shape[1]-1)
    for mm in (args.width_mm, height_mm):
        if not math.isfinite(mm) or not 0 < mm <= 10000:
            raise ValueError("plate dimensions must lie in (0, 10000] mm")
    if not math.isfinite(args.z_step_mm) or args.z_step_mm < 0:
        raise ValueError("layer step must be finite and nonnegative")
    target, z, predicted, (dark, bright) = optical_map(image, t, r, args.encoding, args.z_step_mm)
    triangles = surface(z, args.width_mm, height_mm)
    classes = np.ones(target.shape, dtype="u1")
    classes[target < dark] = 0
    classes[target > bright] = 2
    counts = np.bincount(classes.ravel(), minlength=3)
    clip_map = np.asarray(list(CLIP_COLORS.values()), dtype="u1")[classes]
    err = predicted-target
    inside = err[classes == 1]
    report = {
        "model": "piecewise linear transmission; independent grid samples",
        "source_name": args.image.name, "source_sha256": hashlib.sha256(args.image.read_bytes()).hexdigest(),
        "curve_name": args.curve.name, "curve_sha256": hashlib.sha256(args.curve.read_bytes()).hexdigest(),
        "encoding_for_input_and_prediction": args.encoding,
        "pixels_xy": list(image.shape[::-1]), "size_xy_mm": [args.width_mm, height_mm],
        "grid_pitch_xy_mm": [args.width_mm/(image.shape[1]-1), height_mm/(image.shape[0]-1)],
        "z_step_mm": args.z_step_mm, "thickness_range_mm": [float(z.min()), float(z.max())],
        "usable_linear_transmission": [float(dark), float(bright)], "pixels": int(image.size),
        **{name: int(count) for name, count in zip(CLIP_COLORS, counts)},
        "clipping_map": {"file": "clipping.png", "rgb": CLIP_COLORS,
                         "orientation": "input coordinates, top-left origin",
                         "criterion": "source linear target vs usable transmission; inclusive endpoints"},
        "rmse_linear_all": float(np.sqrt(np.mean(err**2))),
        "rmse_linear_in_range": float(np.sqrt(np.mean(inside**2))) if inside.size else None,
        "triangles": len(triangles), "measurement_status": "prediction; validate physically with the actual print and light",
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    # Publish all files together; a rerun cannot overwrite an earlier plate.
    with tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
        staging = Path(temp)/"plate"
        staging.mkdir()
        write_stl(staging/"panel.stl", triangles)
        write_pgm(staging/"predicted.pgm", predicted, args.encoding)
        Image.fromarray(clip_map).save(staging/"clipping.png")
        (staging/"report.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
        if args.out.exists():
            raise ValueError(f"output path already exists: {args.out}; choose a new directory")
        staging.rename(args.out)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("curve", type=Path)
    parser.add_argument("out", type=Path, help="new output directory")
    parser.add_argument("--width-mm", type=float, required=True)
    parser.add_argument("--height-mm", type=float, help="defaults to equal X/Y sampling pitch")
    parser.add_argument("--encoding", choices=["bt709", "linear"], default="bt709")
    parser.add_argument("--z-step-mm", type=float, default=0, help="optional flat-print layer increment")
    args = parser.parse_args()
    try:
        result = build(args)
    except (ValueError, OSError, OverflowError) as exc:
        parser.exit(2, f"litho: {exc}\n")
    print(f"{args.out} | {result['triangles']:,} triangles | "
          f"clipped {result['clipped_dark']} dark, {result['clipped_bright']} bright")


if __name__ == "__main__":
    main()
