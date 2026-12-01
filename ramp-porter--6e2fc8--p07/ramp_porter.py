#!/usr/bin/env python3
"""Translate GIMP segmented gradients into a portable, sampled SVG ramp."""
import argparse
from bisect import bisect_right
import colorsys
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile
import xml.etree.ElementTree as ET


CURVES = ("linear", "curved", "sine", "sphere-increasing", "sphere-decreasing", "step")
SPACES = ("sRGB", "HSV-CCW", "HSV-CW")
NS = "http://www.w3.org/2000/svg"
EPS = 1e-10


def mix(a, b, t):
    return tuple(x + t * (y - x) for x, y in zip(a, b))


def difference(a, b):
    return 255 * max(abs(x - y) for x, y in zip(a, b))


@dataclass(frozen=True)
class Segment:
    left: float
    middle: float
    right: float
    start: tuple
    end: tuple
    curve: int
    space: int

    def factor(self, x):
        width = self.right - self.left
        u = min(1, max(0, (x - self.left) / width))
        m = (self.middle - self.left) / width
        if self.curve == 5:
            return float(x >= self.middle)
        if self.curve == 1:
            return u ** (math.log(0.5) / math.log(m))
        linear = u / (2*m) if u <= m else 0.5 + (u-m) / (2*(1-m))
        if self.curve == 2:
            return math.sin(linear * math.pi / 2) ** 2
        if self.curve == 3:
            return math.sqrt(max(0, linear * (2-linear)))
        if self.curve == 4:
            return 1 - math.sqrt(max(0, (1-linear) * (1+linear)))
        return linear

    def sample(self, x):
        t = self.factor(x)
        if self.space == 0 or t in (0, 1):
            return self.start if t == 0 else self.end if t == 1 else mix(self.start, self.end, t)
        h1, s1, v1 = colorsys.rgb_to_hsv(*self.start[:3])
        h2, s2, v2 = colorsys.rgb_to_hsv(*self.end[:3])
        sweep = h2 - h1
        if self.space == 1 and sweep <= 0:
            sweep += 1
        if self.space == 2 and sweep >= 0:
            sweep -= 1
        s, v, a = mix((s1, v1, self.start[3]), (s2, v2, self.end[3]), t)
        return (*colorsys.hsv_to_rgb((h1 + sweep*t) % 1, s, v), a)


def parse(data, fallback_name):
    lines = data.decode("utf-8-sig").strip().splitlines()
    if not lines or lines[0].strip() != "GIMP Gradient":
        raise ValueError("expected a GIMP Gradient header")
    named = len(lines) > 1 and lines[1].startswith("Name:")
    name = lines[1][5:].strip() if named else fallback_name
    head = 2 if named else 1
    if len(lines) <= head or not lines[head].strip().isdigit():
        raise ValueError("missing integer segment count")
    count = int(lines[head])
    if not 1 <= count <= 4096 or len(lines) != head + 1 + count:
        raise ValueError("segment count must match the file and be within 1..4096")
    segments = []
    right = 0
    for i, line in enumerate(lines[head+1:], 1):
        fields = line.split()
        try:
            if len(fields) not in (13, 15):
                raise ValueError("expected 13 or 15 fields")
            coords = list(map(float, fields[:11]))
            if any(not 0 <= v <= 1 for v in coords):
                raise ValueError("positions and RGBA must be finite fractions in [0, 1]")
            l, m, r = coords[:3]
            if l != right or not l <= m <= r:
                raise ValueError("positions must be contiguous and ordered")
            curve, space = map(int, fields[11:13])
            if curve not in range(6) or space not in range(3):
                raise ValueError("unknown blend curve or coloring mode")
            if r-l < EPS or (curve != 5 and min(m-l, r-m) <= EPS*(r-l)):
                raise ValueError("collapsed segments and continuous midpoints at an endpoint are unsupported")
            if any(int(v) != 0 for v in fields[13:]):
                raise ValueError("dynamic FG/BG endpoint requires a fixed color")
            segments.append(Segment(l, m, r, tuple(coords[3:7]), tuple(coords[7:11]), curve, space))
            right = r
        except ValueError as exc:
            raise ValueError(f"segment {i} (line {head+i+1}): {exc}") from exc
    if right != 1:
        raise ValueError("last segment must end at 1")
    return name, segments


def stops_for(segments, tolerance, limit):
    stops = []

    def append(x, color):
        if stops and stops[-1] == (x, color):
            return
        if len(stops) >= limit:
            raise ValueError(f"stop limit {limit} exceeded; increase --max-stops or --error")
        stops.append((x, color))

    def fit(seg, left, right, a, b, depth):
        errors = []
        for i in range(1, 8):
            t = i / 8
            errors.append(difference(seg.sample(left+(right-left)*t), mix(a, b, t)))
        if max(errors) <= tolerance * 0.85:
            append(right, b)
            return
        mid = left + (right-left)/2
        if depth >= 64 or mid in (left, right):
            raise ValueError("error budget exceeds available numeric precision")
        color = seg.sample(mid)
        fit(seg, left, mid, a, color, depth+1)
        fit(seg, mid, right, color, b, depth+1)

    for seg in segments:
        if seg.curve == 5:
            if seg.left < seg.middle:
                append(seg.left, seg.start)
                append(seg.middle, seg.start)
            append(seg.middle, seg.end)
            append(seg.right, seg.end)
        else:
            midcolor = seg.sample(seg.middle)
            append(seg.left, seg.start)
            fit(seg, seg.left, seg.middle, seg.start, midcolor, 0)
            fit(seg, seg.middle, seg.right, midcolor, seg.end, 0)
    return stops


def make_svg(name, stops):
    root = ET.Element("svg", xmlns=NS, width="1000", height="140", viewBox="0 0 1000 140")
    ET.SubElement(root, "title").text = name
    grad = ET.SubElement(ET.SubElement(root, "defs"), "linearGradient",
                         {"id": "ramp", "color-interpolation": "sRGB",
                          "x2": "1000", "gradientTransform": "scale(0.001)"})
    for offset, color in stops:
        rgb = ",".join(f"{v*100:.10f}%" for v in color[:3])
        ET.SubElement(grad, "stop", {"offset": repr(offset), "stop-color": f"rgb({rgb})",
                                    "stop-opacity": f"{color[3]:.12f}"})
    ET.SubElement(root, "rect", width="1000", height="140", fill="url(#ramp)")
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n"


def read_stops(svg):
    stops = []
    for node in ET.fromstring(svg).findall(f".//{{{NS}}}stop"):
        rgb = tuple(float(s[:-1])/100 for s in node.get("stop-color")[4:-1].split(","))
        stops.append((float(node.get("offset")), (*rgb, float(node.get("stop-opacity")))))
    return stops


def svg_sample(stops, positions, x):
    idx = bisect_right(positions, x)-1
    if idx == len(stops)-1 or x == positions[idx]:
        return stops[idx][1]
    a, b = stops[idx:idx+2]
    return mix(a[1], b[1], (x-a[0])/(b[0]-a[0]))


def audit(svg, segments):
    stops = read_stops(svg)
    offsets = [p for p, c in stops]
    starts = [s.left for s in segments]
    probes = {i/8192 for i in range(8193)}
    for a,b in zip(offsets, offsets[1:]):
        probes.update(a + (b-a)*i/31 for i in range(32))
    for x in offsets:
        probes.update(p for p in (math.nextafter(x,0), x, math.nextafter(x,1)) if 0 <= p <= 1)
    worst = (-1, 0, 0)
    for x in sorted(probes):
        index = bisect_right(starts, x)-1
        err = difference(segments[index].sample(x), svg_sample(stops, offsets, x))
        if err > worst[0]:
            worst = (err, x, index+1)
    return dict(max_error_codes=worst[0], worst_offset=worst[1], worst_segment=worst[2],
                distinct_positions=len(probes))


def export(source, dest, budget, limit):
    if not math.isfinite(budget) or not 0.001 <= budget <= 255:
        raise ValueError("--error must be a finite number within 0.001..255 code values")
    if not 2 <= limit <= 65536:
        raise ValueError("--max-stops must be within 2..65536")
    if dest.exists():
        raise ValueError(f"output already exists: {dest}; choose a new bundle directory")
    data = source.read_bytes()
    name, segments = parse(data, source.stem)
    stops = stops_for(segments, budget, limit)
    svg = make_svg(name, stops)
    result = audit(svg, segments)
    if result["max_error_codes"] > budget:
        raise ValueError(f"saved-stop audit exceeded budget: {result}")
    report = {"name": name, "input_sha256": hashlib.sha256(data).hexdigest(),
              "svg_sha256": hashlib.sha256(svg).hexdigest(), "requested_error_codes": budget,
              "stop_count": len(stops), "segment_count": len(segments), "audit": result,
              "metric": "max absolute straight sRGB or alpha component difference times 255",
              "scope": "finite sample grid plus each stop interval and both sides of boundaries"}
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".ramp-") as tmp:
        bundle = Path(tmp)/"bundle"
        bundle.mkdir()
        (bundle/"gradient.svg").write_bytes(svg)
        (bundle/"audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        (bundle/"stops.csv").write_text("offset,red,green,blue,alpha\n"+"".join(
            ",".join(map(str, (x,*rgba)))+"\n" for x,rgba in read_stops(svg)), encoding="utf-8")
        bundle.rename(dest)
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", type=Path, help="GIMP .ggr file")
    cli.add_argument("output", type=Path, help="new output directory, parent must exist")
    cli.add_argument("--error", type=float, default=1, help="channel tolerance in 0..255 units (default 1)")
    cli.add_argument("--max-stops", type=int, default=4096, help="fail if this many stops are insufficient")
    args = cli.parse_args()
    try:
        report = export(args.input, args.output, args.error, args.max_stops)
    except (ValueError, OSError, ET.ParseError) as exc:
        cli.exit(2, f"ramp-porter: {exc}\n")
    print(f'{report["name"]}: {report["stop_count"]} stops, maximum sampled error '
          f'{report["audit"]["max_error_codes"]:.6g} / 255 → {args.output}')


if __name__ == "__main__":
    main()
