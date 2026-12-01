#!/usr/bin/env python3
"""A print-raster interlacer and on-disk view verifier."""
import argparse
import hashlib
import json
import math
import os
import sys
import tempfile
from bisect import bisect_left
from contextlib import contextmanager
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

TRANSPOSE = Image.Transpose.TRANSPOSE
MAX_PIXELS = 48_000_000


def number(value, field):
    if isinstance(value, bool) or len(str(value)) > 32:
        raise ValueError(f"{field}: supply a finite decimal")
    try:
        decimal = Decimal(str(value))
        if not decimal.is_finite() or not -9 <= decimal.as_tuple().exponent <= 6:
            raise ValueError
        return Fraction(decimal)
    except (InvalidOperation, ValueError) as error:
        raise ValueError(f"{field}: supply a finite decimal (at most nine places)") from error


def label(value):
    return format(Decimal(value.numerator) / Decimal(value.denominator), 'f')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def save_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


@dataclass(frozen=True)
class Job:
    dpi: Fraction
    lpi: Fraction
    phase: Fraction
    ridges: str
    order: str
    paths: tuple
    step: Fraction
    side: int
    span_mm: Fraction

    @classmethod
    def parse(cls, plan, base):
        require(isinstance(plan, dict) and type(plan.get("schema")) is int and plan["schema"] == 1,
                "expected project schema 1")
        dpi, lpi, phase = (number(plan[k], k) for k in ("dpi", "lpi", "phase"))
        require(72 <= dpi <= 2400 and 1 <= lpi <= 300, "DPI range 72–2400, LPI range 1–300")
        require(plan["ridges"] in ("vertical", "horizontal"), "ridges: vertical or horizontal")
        require(plan["order"] in ("forward", "reverse"), "order: forward or reverse")
        frames = plan["frames"]
        require(isinstance(frames, list) and 2 <= len(frames) <= 16, "supply 2–16 frames")
        require(all(isinstance(p, str) and p.strip() for p in frames), "expected PNG frame paths")
        require(dpi >= len(frames) * lpi, "need at least one pixel per view per lenticule")
        c = plan["calibration"]
        require(isinstance(c, dict), "expected calibration object")
        step, side = number(c["step"], "step"), c["side"]
        span = number(c["span_mm"], "span_mm")
        require(type(side) is int and 1 <= side <= 12 and step > 0, "positive step and 1–12 side bands")
        require(lpi > step * side and 2 * (lpi + step * side) <= dpi, "calibration range under-sampled")
        require(50 <= span <= 250, "calibration pattern span: 50–250 mm")
        return cls(dpi, lpi, phase % 1, plan["ridges"], plan["order"],
                   tuple(base / p for p in frames), step, side, span)

    def orient(self, image):
        return image.transpose(TRANSPOSE) if self.ridges == "vertical" else image


@contextmanager
def open_rgb8(path):
    """Pillow maps 16-bit truecolor to RGB; inspect the source header first."""
    with path.open("rb") as stream:
        header = stream.read(26)
        require(header[:16] == b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR" and header[24:26] == b"\x08\x02",
                f"{path.name}: expected opaque 8-bit truecolor RGB PNG")
        stream.seek(0)
        with Image.open(stream) as image:
            require(not image.is_animated and "transparency" not in image.info,
                    f"{path.name}: expected an opaque single-frame RGB PNG")
            require(image.getexif().get(274, 1) == 1, f"{path.name}: bake EXIF orientation into pixels")
            yield image


def open_frames(job):
    frames, size = [], None
    for path in job.paths:
        with open_rgb8(path) as image:
            size = size or image.size
            require(image.size == size, f"{path.name}: frame dimensions differ")
            require(math.prod(size) * len(job.paths) <= MAX_PIXELS, "combined frame pixel limit exceeded")
            frames.append(job.orient(image.copy()))
    require(frames[0].height >= math.ceil(job.dpi / job.lpi),
            "image must span at least one complete lenticule")
    return frames


def selectors(length, dpi, lpi, phase, count, reverse=False):
    """Evaluate (x + 1/2)*LPI/DPI + phase with a constant integer increment."""
    delta = lpi / dpi
    start = phase + delta / 2
    den = math.lcm(start.denominator, delta.denominator)
    rem = start.numerator * (den // start.denominator)
    inc = delta.numerator * (den // delta.denominator)
    order = []
    for _ in range(length):
        view = (rem % den) * count // den
        order.append(count - 1 - view if reverse else view)
        rem += inc
    return order


def compose(job, frames):
    width, height = frames[0].size
    stride = width * 3
    sources = [f.tobytes() for f in frames]
    owners = selectors(height, job.dpi, job.lpi, job.phase, len(frames), job.order == "reverse")
    rows = (sources[v][y * stride:(y + 1) * stride] for y, v in enumerate(owners))
    return job.orient(Image.frombytes("RGB", (width, height), b''.join(rows)))


def chart_image(job):
    def mm(value):
        return round(float(value * job.dpi) / 25.4)

    small = ImageFont.load_default(size=max(7, mm(2.5)))
    candidates = [job.lpi + i * job.step for i in range(-job.side, job.side + 1)]
    longest_label = max(small.getbbox(label(value))[2] for value in candidates)
    left = max(mm(23), mm(5) + longest_label)
    pattern_width, top, row = mm(job.span_mm), mm(17), mm(5)
    width = left + pattern_width + mm(5)
    height = top + (2 * job.side + 1) * row + mm(26)
    require(width * height <= 24_000_000, "pitch chart exceeds 24 million pixels; reduce span, bands or DPI")
    sheet = Image.new("L", (width, height), 255)
    draw = ImageDraw.Draw(sheet)
    large = ImageFont.load_default(size=max(10, mm(3.6)))
    draw.text((mm(3), mm(2)), "PITCH TEST", font=large, fill=0)
    draw.text((mm(3), mm(8)), f"{label(job.dpi)} PPI   /   PRINT 100%   /   {job.ridges.upper()} RIDGES",
              font=small, fill=0)
    draw.text((mm(3), top - mm(3.7)), "LPI", font=small, fill=0)
    draw.line((left, top - mm(1.2), left + pattern_width - 1, top - mm(1.2)), fill=0, width=1)
    patterns = []
    values_by_pattern = {}
    for candidate in candidates:
        raw = bytes(v * 255 for v in selectors(pattern_width, job.dpi, candidate, 0, 2))
        patterns.append((candidate, raw))
        values_by_pattern.setdefault(raw, []).append(label(candidate))
    duplicates = [values for values in values_by_pattern.values() if len(values) > 1]
    if duplicates:
        groups = " | ".join(", ".join(values) for values in duplicates)
        raise ValueError(f"chart has {len(values_by_pattern)} distinct raster pattern(s) for {len(patterns)} candidates; "
                         f"identical LPI groups: {groups}. Increase step or span_mm.")
    bands = []
    for i, (candidate, raw) in enumerate(patterns):
        y = top + i * row
        draw.text((mm(3), y), label(candidate), font=small, fill=0)
        band = Image.frombytes("L", (pattern_width, 1), raw)
        sheet.paste(band.resize((pattern_width, row - max(1, mm(.5))), Image.Resampling.NEAREST), (left, y))
        sample_y = y + (row - max(1, mm(.5))) // 2
        start = [left, sample_y] if job.ridges == "vertical" else [sample_y, width - 1 - left]
        difference = None if i == 0 else sum(a != b for a, b in zip(patterns[i-1][1], raw))
        bands.append({"lpi": label(candidate), "scan_start_px": start,
                      "different_from_previous_px": difference})
    y = top + len(bands) * row + mm(.8)
    draw.text((mm(3), y), "Align lens ridges. Tilt the sheet at viewing distance.", font=small, fill=0)
    draw.text((mm(3), y + mm(4)), "Choose the band that switches evenly from end to end.", font=small, fill=0)
    y = height - mm(9)
    draw.line((left, y, left + mm(25), y), fill=0, width=max(1, mm(.15)))
    for end in (left, left + mm(25)):
        draw.line((end, y - mm(1), end, y + mm(1)), fill=0, width=max(1, mm(.15)))
    draw.text((left, y + mm(1)), "25 mm  |  measure between ticks", font=small, fill=0)
    image = sheet if job.ridges == "vertical" else sheet.transpose(Image.Transpose.ROTATE_90)
    receipt = {"size_px": list(image.size), "requested_ppi": label(job.dpi), "ridges": job.ridges,
               "scan_length_px": pattern_width, "span_mm_actual": round(25.4 * pattern_width / float(job.dpi), 5),
               "scan_step_px": [1, 0] if job.ridges == "vertical" else [0, -1], "bands": bands,
               "scope": "binary print raster difference, physical visibility not measured"}
    return image, receipt


def inverse_groups(job, length):
    """Independent direct rational arithmetic to classify the actual artifact's scanlines."""
    count = len(job.paths)
    groups = [[] for _ in range(count)]
    for position in range(length):
        lens = Fraction(2 * position + 1, 2) / (job.dpi / job.lpi) + job.phase
        slot = math.floor(lens * count) % count
        idx = count - 1 - slot if job.order == "reverse" else slot
        groups[idx].append(position)
    return groups


def nearest(lines, x):
    right = bisect_left(lines, x)
    if right == len(lines):
        return lines[-1]
    if right and x - lines[right - 1] <= lines[right] - x:
        return lines[right - 1]
    return lines[right]


def audit(job, frames, path, directory):
    with open_rgb8(path) as image:
        size = image.size
        expected_size = frames[0].size[::-1] if job.ridges == "vertical" else frames[0].size
        require(size == expected_size, "proof and source dimensions differ")
        density = image.info.get("dpi", ())
        raster = job.orient(image.copy())
    groups = inverse_groups(job, raster.height)
    stride = raster.width * 3
    raw = raster.tobytes()
    views = []
    for i, (lines, frame) in enumerate(zip(groups, frames)):
        require(lines, f"view {i + 1} has no sampled scanline")
        src = frame.tobytes()
        def sampled(buffer):
            return Image.frombytes("RGB", (raster.width, len(lines)),
                                   b''.join(buffer[y*stride:(y+1)*stride] for y in lines))
        diff = ImageChops.difference(sampled(raw), sampled(src))
        channels = diff.split()
        max_channel = ImageChops.lighter(ImageChops.lighter(channels[0], channels[1]), channels[2])
        wrong = raster.width * len(lines) - max_channel.histogram()[0]
        lookup = [nearest(lines, y) for y in range(raster.height)]
        restored = Image.frombytes("RGB", frame.size,
                                   b''.join(raw[y*stride:(y+1)*stride] for y in lookup))
        view_path = directory / f"view-{i+1:02}.png"
        job.orient(restored).save(view_path)
        mae = sum(ImageStat.Stat(ImageChops.difference(frame, restored)).mean) / 3
        views.append({"view": i + 1, "source": job.paths[i].name, "source_sha256": digest(job.paths[i]),
                      "sample_lines": len(lines), "tested_pixels": len(lines) * raster.width,
                      "wrong_pixels": wrong, "nearest_fill_mae_0_to_255": round(mae, 5),
                      "reconstructed": view_path.name})
    density_ok = len(density) == 2 and all(abs(float(job.dpi) - d) <= 0.0127001 for d in density)
    result = {"passed": density_ok and all(v["wrong_pixels"] == 0 for v in views),
              "scope": "digital scanline placement and PNG density",
              "interlaced_sha256": digest(path), "pixels": list(size),
              "nominal_size_mm": [round(v / float(job.dpi) * 25.4, 5) for v in size],
              "dpi_requested": label(job.dpi), "dpi_read": list(density), "density_passed": density_ok,
              "lpi": label(job.lpi), "pitch_pixels_exact": str(job.dpi / job.lpi),
              "phase_cycles_normalized": label(job.phase), "ridges": job.ridges, "order": job.order,
              "views": views}
    save_json(directory / "preflight.json", result)
    return result


@contextmanager
def output_tree(path):
    require(not path.exists(), f"output already exists: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp) / 'proof'
        staged.mkdir()
        yield staged
        require(not path.exists(), f"output already exists: {path}")
        staged.rename(path)


def save_print(image, path, job):
    dpi = float(job.dpi)
    image.save(path, format="PNG", dpi=(dpi, dpi))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    init = sub.add_parser("init", help="save a re-openable frame plan")
    init.add_argument("plan", type=Path)
    init.add_argument("frames", nargs="+", type=Path)
    init.add_argument("--dpi", default="600")
    init.add_argument("--lpi", default="50.2")
    init.add_argument("--phase", default="0")
    init.add_argument("--ridges", choices=["vertical", "horizontal"], default="vertical")
    init.add_argument("--order", choices=["forward", "reverse"], default="forward")
    for name, helptext in (("build", "produce a complete proof"), ("chart", "produce just the pitch chart"),
                           ("check", "check an existing interlaced file against sources")):
        cmd = sub.add_parser(name, help=helptext)
        cmd.add_argument("plan", type=Path)
        if name == "check":
            cmd.add_argument("png", type=Path)
        cmd.add_argument("out", type=Path, help="new directory")
    args = p.parse_args()
    try:
        if args.action == "init":
            conf = {"schema": 1, "dpi": args.dpi, "lpi": args.lpi, "phase": args.phase,
                    "ridges": args.ridges, "order": args.order,
                    "frames": [os.path.relpath(f.resolve(), args.plan.parent.resolve()) for f in args.frames],
                    "calibration": {"step": "0.1", "side": 4, "span_mm": 127}}
            job = Job.parse(conf, args.plan.parent)
            open_frames(job)
            with args.plan.open("x", encoding="utf-8") as f:
                f.write(json.dumps(conf, ensure_ascii=False, indent=2) + "\n")
            print(f"saved {args.plan} | {len(job.paths)} ordered views")
            return 0
        job = Job.parse(json.loads(args.plan.read_text(encoding="utf-8")), args.plan.parent)
        with output_tree(args.out) as dest:
            if args.action in ("chart", "build"):
                chart, chart_report = chart_image(job)
                save_print(chart, dest / "pitch-chart.png", job)
                save_json(dest / "pitch-chart.json", chart_report)
            if args.action == "chart":
                print(f"{args.out}/pitch-chart.png | {2 * job.side + 1} candidate bands")
                return 0
            frames = open_frames(job)
            artifact = args.png if args.action == "check" else dest / "interlaced.png"
            if args.action == "build":
                save_print(compose(job, frames), artifact, job)
            report = audit(job, frames, artifact, dest)
        total = sum(v["wrong_pixels"] for v in report["views"])
        print(f"{'PASS' if report['passed'] else 'FAIL'} | {len(frames)} views | {total} wrong sampled pixels"
              f" | density {'OK' if report['density_passed'] else 'failed'} | {args.out}/preflight.json")
        return 0 if report["passed"] else 1
    except (OSError, ValueError, KeyError, TypeError, SyntaxError, Image.DecompressionBombError) as error:
        print(f"proof: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
