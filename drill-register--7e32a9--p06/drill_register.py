"""Audit paired KiCad decimal Excellon files, using millimetres throughout."""

import argparse
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
from fractions import Fraction
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

MM_PER_INCH = Decimal("25.4")
AXIS = r"[+-]?(?:[0-9]{1,8}\.[0-9]{1,12}|\.[0-9]{1,12})"
POINT = rf"X({AXIS})Y({AXIS})"
DRILL = re.compile(POINT)
ALTERNATE = re.compile(rf"{POINT}G85{POINT}")
RAPID = re.compile(rf"G00{POINT}")
LINEAR = re.compile(rf"G01{POINT}")
TOOL_DEFINITION = re.compile(rf"T([0-9]{{1,4}})C({AXIS})")
TOOL_SELECT = re.compile(r"T([0-9]{1,4})")
FILE_FUNCTION = re.compile(r";\s*#@! TF\.FileFunction,(Plated|NonPlated),[0-9]+,[0-9]+,(PTH|NPTH)")
ROLE_ATTRIBUTES = {"PTH": "Plated", "NPTH": "NonPlated"}
SVG_NS = "http://www.w3.org/2000/svg"


class ParseError(ValueError):
    """Input could not be interpreted safely within the KiCad profile."""


@dataclass(frozen=True)
class Feature:
    role: str
    tool: int
    line: int
    diameter: Decimal
    start: tuple[Decimal, Decimal]
    end: tuple[Decimal, Decimal]
    kind: str

    @property
    def identifier(self):
        return f"{self.role}:{self.line}"

    def bounds(self):
        radius = self.diameter / 2
        return (
            min(self.start[0], self.end[0]) - radius,
            min(self.start[1], self.end[1]) - radius,
            max(self.start[0], self.end[0]) + radius,
            max(self.start[1], self.end[1]) + radius,
        )

    def as_dict(self):
        return {
            "id": self.identifier, "role": self.role, "tool": self.tool, "source_line": self.line,
            "kind": self.kind, "diameter_mm": float(self.diameter),
            "start_mm": list(map(float, self.start)), "end_mm": list(map(float, self.end)),
        }


@dataclass
class DrillFile:
    role: str
    units: str
    tools: dict[int, Decimal]
    features: list[Feature]
    role_verified: bool


def parse(data, role):
    """Read KiCad absolute decimal Excellon with standard or minimal header."""
    if role not in ROLE_ATTRIBUTES:
        raise ValueError("role must be PTH or NPTH")

    tools = {}
    features = []
    phase = "start"
    units = None
    format_units = None
    factor = None
    active_tool = None
    route = None
    route_state = None
    absolute = False
    role_verified = False

    def fail(message):
        raise ParseError(f"{role}:{line_no}: {message}")

    def point(x, y):
        return Decimal(x) * factor, Decimal(y) * factor

    def add(start, end, source, kind):
        if active_tool is None:
            fail("feature requires a selected tool")
        if kind == "slot" and start == end:
            fail("slot endpoints must differ")
        features.append(Feature(role, active_tool, source, tools[active_tool], start, end, kind))

    line_no = 0
    for line_no, raw in enumerate(data.lstrip("\ufeff").splitlines(), 1):
        code = raw.strip()
        if not code:
            continue
        if code.startswith(";"):
            if code.startswith("; FORMAT="):
                match = re.fullmatch(r"; FORMAT=\{[^/]+/ absolute / (metric|inch) / decimal\}", code)
                if phase != "header" or not match or format_units is not None:
                    fail("unsupported FORMAT; export absolute decimal Excellon")
                format_units = "mm" if match[1] == "metric" else "in"
                if units is not None and units != format_units:
                    fail("FORMAT and unit declaration disagree")
            match = FILE_FUNCTION.fullmatch(code)
            if "TF.FileFunction," in code:
                if not match or match.groups() != (ROLE_ATTRIBUTES[role], role):
                    fail("file role does not match the selected PTH/NPTH input")
                role_verified = True
            continue
        if phase == "start":
            if code != "M48":
                fail("missing M48 header")
            phase = "header"
            continue
        if phase == "header":
            if code in ("METRIC", "INCH") and factor is None:
                units = "mm" if code == "METRIC" else "in"
                if format_units is not None and units != format_units:
                    fail("FORMAT and unit declaration disagree")
                factor = Decimal(1) if units == "mm" else MM_PER_INCH
            elif code == "FMAT,2":
                continue
            elif code == "%" and factor is not None:
                phase = "body"
            elif (match := TOOL_DEFINITION.fullmatch(code)) and factor is not None:
                tool, diameter = int(match[1]), Decimal(match[2]) * factor
                if tool == 0 or tool in tools or diameter <= 0:
                    fail("invalid or duplicate tool definition")
                tools[tool] = diameter
            else:
                fail("unsupported header; use decimal zero format and explicit units")
            continue
        if phase == "end":
            fail("unexpected content after M30")
        if route_state:
            if route_state == "rapid" and code == "M15":
                route_state = "lowered"
            elif route_state == "lowered" and (match := LINEAR.fullmatch(code)):
                add(route[0], point(*match.groups()), route[1], "slot")
                route_state = "cut"
            elif route_state == "cut" and code == "M16":
                route_state = "raised"
            elif route_state == "raised" and code == "G05":
                route_state = None
            else:
                fail("unsupported route; expected one straight cut followed by M16/G05")
            continue
        if code == "G90":
            absolute = True
        elif code == "G05":
            continue
        elif code == "M30":
            phase = "end"
        elif (match := TOOL_SELECT.fullmatch(code)):
            active_tool = int(match[1])
            if active_tool not in tools:
                fail("selection of an undefined tool")
        elif absolute and (match := DRILL.fullmatch(code)):
            position = point(*match.groups())
            add(position, position, line_no, "hole")
        elif absolute and (match := ALTERNATE.fullmatch(code)):
            add(point(match[1], match[2]), point(match[3], match[4]), line_no, "slot")
        elif absolute and (match := RAPID.fullmatch(code)):
            route = (point(*match.groups()), line_no)
            route_state = "rapid"
        else:
            fail(f"unsupported body command {code[:100]!r}; use absolute decimal KiCad export")
    if phase != "end":
        fail("file ended before M30")
    return DrillFile(role, units, tools, features, role_verified)


def cross(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def point_segment_distance_squared(point, start, end):
    dx, dy = end[0] - start[0], end[1] - start[1]
    px, py = point[0] - start[0], point[1] - start[1]
    length_squared = dx * dx + dy * dy
    along = px * dx + py * dy
    if along <= 0:
        return px * px + py * py
    if along >= length_squared:
        qx, qy = point[0] - end[0], point[1] - end[1]
        return qx * qx + qy * qy
    return (px * dy - py * dx) ** 2 / length_squared


def centreline_distance_squared(left, right):
    a, b, c, d = (tuple(map(Fraction, point)) for point in (left.start, left.end, right.start, right.end))
    if cross(a, b, c) * cross(a, b, d) < 0 and cross(c, d, a) * cross(c, d, b) < 0:
        return Fraction(0)
    return min(
        point_segment_distance_squared(a, c, d), point_segment_distance_squared(b, c, d),
        point_segment_distance_squared(c, a, b), point_segment_distance_squared(d, a, b),
    )


def nominal_clearance(squared_distance, radius):
    with localcontext() as context:
        context.prec = 60
        value = Decimal(squared_distance.numerator) / Decimal(squared_distance.denominator)
        return float(value.sqrt() - radius)


def findings(features, minimum):
    """Classify cuts by exact squared distances and report their signed gaps."""
    active = []
    matches = []
    for bounds, _, feature in sorted((f.bounds(), f.identifier, f) for f in features):
        active = [(box, other) for box, other in active if box[2] + minimum >= bounds[0]]
        for box, other in active:
            if box[1] > bounds[3] + minimum or bounds[1] > box[3] + minimum:
                continue
            squared_distance = centreline_distance_squared(other, feature)
            radius = (other.diameter + feature.diameter) / 2
            contact = Fraction(radius) ** 2
            if {feature.start, feature.end} == {other.start, other.end}:
                code = "role-conflict" if feature.role != other.role else "duplicate-centreline"
            elif squared_distance == contact:
                code = "touching"
            elif squared_distance < contact:
                code = "overlap"
            elif squared_distance < (Fraction(radius) + Fraction(minimum)) ** 2:
                code = "below-minimum-clearance"
            else:
                continue
            matches.append({
                "code": code, "features": sorted((feature.identifier, other.identifier)),
                "nominal_clearance_mm": 0.0 if code == "touching" else nominal_clearance(squared_distance, radius),
            })
        active.append((bounds, feature))
    return sorted(matches, key=lambda item: (item["features"], item["code"]))


def clearance_limit(value):
    try:
        decimal = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("minimum clearance must be a nonnegative decimal in millimetres") from exc
    if (not decimal.is_finite() or not 0 <= decimal <= Decimal("99999999.999999999999")
            or decimal.as_tuple().exponent < -12):
        raise ValueError("minimum clearance must be a nonnegative decimal with at most eight integer and twelve fractional digits")
    return decimal

def audit(pth, npth, minimum_clearance_mm=0):
    minimum = clearance_limit(minimum_clearance_mm)
    files = (pth, npth)
    features = pth.features + npth.features
    counts = Counter((feature.role, feature.kind) for feature in features)
    usage = Counter((feature.role, feature.tool, feature.kind) for feature in features)
    bounds = [f.bounds() for f in features]
    extent = None if not bounds else list(map(float, (
        min(box[0] for box in bounds), min(box[1] for box in bounds),
        max(box[2] for box in bounds), max(box[3] for box in bounds),
    )))
    return {
        "schema_version": 1,
        "units": "mm",
        "minimum_clearance_mm": float(minimum),
        "sources": {
            source.role: {"input_units": source.units, "role_verified": source.role_verified}
            for source in files
        },
        "counts": {source.role: {kind: counts[source.role, kind] for kind in ("hole", "slot")} for source in files},
        "tools": {
            source.role: [
                {"number": number, "diameter_mm": float(diameter),
                 "hole": usage[source.role, number, "hole"], "slot": usage[source.role, number, "slot"]}
                for number, diameter in sorted(source.tools.items())
            ] for source in files
        },
        "bounds_mm": extent,
        "features": [feature.as_dict() for feature in features],
        "findings": findings(features, minimum),
    }


def svg(report):
    """Draw a to-scale, self-contained SVG using the entire cut bounds."""
    x0, y0, x1, y1 = report["bounds_mm"] or (-5, -5, 5, 5)
    margin = max(1, (x1 - x0) * 0.05, (y1 - y0) * 0.05)
    root = ET.Element("svg", {
        "xmlns": SVG_NS,
        "viewBox": f"{x0 - margin:.15g} {-y1 - margin:.15g} {x1 - x0 + 2 * margin:.15g} {y1 - y0 + 2 * margin:.15g}",
        "role": "img", "aria-label": "Drill cut overlay. Blue plated, purple non-plated, red with findings.",
    })
    ET.SubElement(root, "title").text = "Drill Register overlay"
    ET.SubElement(root, "desc").text = "Blue marks plated cuts and purple marks non-plated cuts. Red marks cuts with findings."
    ET.SubElement(root, "rect", {
        "x": f"{x0 - margin:.15g}", "y": f"{-y1 - margin:.15g}", "width": f"{x1 - x0 + 2 * margin:.15g}",
        "height": f"{y1 - y0 + 2 * margin:.15g}", "fill": "#f7f4ed",
    })
    affected = {identifier for finding in report["findings"] for identifier in finding["features"]}
    for feature in report["features"]:
        x, y = feature["start_mm"]
        end_x, end_y = feature["end_mm"]
        diameter = feature["diameter_mm"]
        color = "#c63d28" if feature["id"] in affected else {"PTH": "#125b83", "NPTH": "#784c92"}[feature["role"]]
        if feature["kind"] == "hole":
            shape = ET.SubElement(root, "circle", {"cx": f"{x:.15g}", "cy": f"{-y:.15g}", "r": f"{diameter / 2:.15g}", "fill": color})
        else:
            shape = ET.SubElement(root, "line", {
                "x1": f"{x:.15g}", "y1": f"{-y:.15g}", "x2": f"{end_x:.15g}", "y2": f"{-end_y:.15g}",
                "stroke": color, "stroke-width": f"{diameter:.15g}", "stroke-linecap": "round",
            })
        ET.SubElement(shape, "title").text = f"{feature['id']} · Ø{diameter:.15g} mm"
    ET.indent(root)
    return ET.tostring(root, encoding="unicode") + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pth", type=Path, required=True, help="plated Excellon file")
    parser.add_argument("--npth", type=Path, required=True, help="non-plated Excellon file")
    parser.add_argument("--out", type=Path, required=True, help="output path prefix for JSON and SVG")
    parser.add_argument("--minimum-clearance-mm", default="0", help="flag positive gaps below this threshold")
    parser.add_argument("--fail-on-findings", action="store_true", help="exit 2 if the report contains findings")
    args = parser.parse_args(argv)
    json_path = Path(f"{args.out}.json")
    svg_path = Path(f"{args.out}.svg")
    try:
        if args.pth.samefile(args.npth):
            raise ValueError("use separate PTH and NPTH files")
        if any(output.exists() for output in (json_path, svg_path)):
            raise ValueError("output already exists; select a new prefix")
        report = audit(parse(args.pth.read_text(encoding="utf-8"), "PTH"),
                       parse(args.npth.read_text(encoding="utf-8"), "NPTH"), args.minimum_clearance_mm)
        json_text = json.dumps(report, indent=2) + "\n"
        svg_text = svg(report)
        with json_path.open("x", encoding="utf-8") as file:
            file.write(json_text)
        try:
            with svg_path.open("x", encoding="utf-8") as file:
                file.write(svg_text)
        except OSError:
            json_path.unlink()
            raise
    except (ValueError, OSError) as exc:
        print(f"drill-register: {exc}", file=sys.stderr)
        return 1
    print(f"{len(report['features'])} features; {len(report['findings'])} finding(s)")
    for role, source in report["sources"].items():
        if not source["role_verified"]:
            print(f"{role} role supplied by user (no file function in header)", file=sys.stderr)
    print(f"{json_path}\n{svg_path}")
    return 2 if args.fail_on_findings and report["findings"] else 0


if __name__ == "__main__":
    sys.exit(main())
