"""Render idealized, geared rose-engine cuts in physical millimetres."""
import argparse
from contextlib import ExitStack
import cmath
from dataclasses import dataclass
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import re
import tempfile
from xml.etree import ElementTree as ET

TAU = math.tau
ROUND_ERROR = 0.000071  # 4 decimal places, two coordinates
MAX_POINTS = 500_000


def fields(mapping, required, optional=()):
    if not isinstance(mapping, dict) or set(required) - mapping.keys() or mapping.keys() - set((*required, *optional)):
        raise ValueError(f"expected fields {required}, optional {optional}")


def number(value, low, high):
    if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"expected finite number in [{low}, {high}], got {value!r}")
    return value


def integer(value, low, high):
    if type(value) is not int:
        raise ValueError("expected an integer")
    return number(value, low, high)


def color(value):
    if not isinstance(value, str) or not re.fullmatch(r"#[a-fA-F0-9]{6}", value):
        raise ValueError("use a six-digit hex color")
    return value


@dataclass(frozen=True)
class Cut:
    center: complex
    radius: float
    waves: tuple

    @property
    def turns(self):
        return math.lcm(*(wave[0].denominator for wave in self.waves if wave[1]))

    @property
    def terms(self):
        terms = [(1, self.radius)]
        for ratio, amplitude, phase in self.waves:
            phase_factor = cmath.rect(amplitude / 2, phase)
            terms.extend([(1 + float(ratio), phase_factor), (1 - float(ratio), phase_factor.conjugate())])
        return terms


def group_cuts(group, width, height):
    fields(group, ("center", "radius", "cuts", "feed", "cams", "ink", "tip"))
    if not isinstance(group["center"], list) or len(group["center"]) != 2:
        raise ValueError("center needs x,y")
    center = complex(*(number(v, 0, 1000) for v in group["center"]))
    count = integer(group["cuts"], 1, 100)
    base = number(group["radius"], 0.01, 1000)
    feed = number(group["feed"], -100, 100)
    tip = number(group["tip"], 0.02, 5)
    color(group["ink"])
    cams = []
    if not isinstance(group["cams"], list) or len(group["cams"]) > 8:
        raise ValueError("expected up to eight cams")
    for cam in group["cams"]:
        fields(cam, ("gear", "lift", "phase", "index"))
        if not isinstance(cam["gear"], str) or not re.fullmatch(r"-?[0-9]{1,3}(/[1-9][0-9]{0,2})?", cam["gear"]):
            raise ValueError("gear must be a signed integer or a rational string")
        gear = Fraction(cam["gear"])
        if not 0 < abs(gear) <= 64:
            raise ValueError("gear magnitude must be greater than zero and at most 64")
        cams.append((gear, number(cam["lift"], -100, 100), number(cam["phase"], -3600, 3600), number(cam["index"], -360, 360)))
    for index in range(count):
        radius = base + index * feed
        lift = sum(abs(cam[1]) for cam in cams)
        clearance = min(center.real, center.imag, width-center.real, height-center.imag)
        if radius <= lift or radius + lift + tip/2 > clearance:
            raise ValueError("cut would cross the spindle or exceed paper")
        waves = tuple((gear, amp, math.radians(phase + index * step)) for gear, amp, phase, step in cams)
        cut = Cut(center, radius, waves)
        if cut.turns > 64:
            raise ValueError("joint gear cycle exceeds 64 spindle turns")
        yield cut


def trace(cut, tolerance, remaining):
    """Certify chord interpolation using a local upper bound on |z''|."""
    terms = cut.terms
    second = sum(abs(c) * k*k for k, c in terms)
    third = sum(abs(c) * abs(k)**3 for k, c in terms)

    def evaluate(t, order):
        return sum(c * (1j*k)**order * cmath.exp(1j*k*t) for k, c in terms)

    end = TAU * cut.turns
    intervals = [(0., end)]
    vertices = [(0., cut.center + evaluate(0, 0))]
    bound_max = 0.
    while intervals:
        a, b = intervals.pop()
        middle = (a+b)/2
        h = b-a
        local = min(second, abs(evaluate(middle, 2)) + third*h/2)
        error = local*h*h/8 + ROUND_ERROR
        if error <= tolerance:
            if len(vertices) >= remaining:
                raise ValueError("vertex budget exceeded; increase tolerance or simplify the recipe")
            vertices.append((b, cut.center + evaluate(b, 0)))
            bound_max = max(bound_max, error)
        else:
            intervals.extend([(middle, b), (a, middle)])
    return vertices, bound_max


def pen_starts(loops):
    """Shortest chain of sampled entry points within one ink group."""
    previous = {i * len(loops[0]) // 96: 0.0 for i in range(96)}
    parents = []
    for left, right in zip(loops, loops[1:]):
        candidates = sorted({i * len(right) // 96 for i in range(96)})
        costs, back = {}, {}
        for j in candidates:
            costs[j], back[j] = min((cost + abs(left[i] - right[j]), i) for i, cost in previous.items())
        parents.append(back)
        previous = costs
    starts = [min(previous, key=previous.get)]
    for back in reversed(parents):
        starts.append(back[starts[-1]])
    return starts[::-1]


def render(recipe, bare=False, pen_order=False):
    fields(recipe, ("title", "paper", "ground", "tolerance", "groups"))
    if not isinstance(recipe["title"], str) or not recipe["title"].strip():
        raise ValueError("provide a title")
    if not isinstance(recipe["paper"], list) or len(recipe["paper"]) != 2:
        raise ValueError("paper needs width,height")
    width, height = [number(v, 1, 1000) for v in recipe["paper"]]
    ground = color(recipe["ground"])
    tolerance = number(recipe["tolerance"], 0.001, 2)
    groups = recipe["groups"]
    if not isinstance(groups, list) or not 1 <= len(groups) <= 64:
        raise ValueError("provide one to 64 groups")
    root = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width=f"{width}mm", height=f"{height}mm", viewBox=f"0 0 {width} {height}")
    ET.SubElement(root, "title").text = recipe["title"]
    if not bare:
        ET.SubElement(root, "rect", width="100%", height="100%", fill=ground)
    rows = []
    total = 0
    for index, group in enumerate(groups, 1):
        layer = ET.SubElement(root, "g", {"id":f"cut-group-{index}", "fill":"none", "stroke":color(group.get("ink") if isinstance(group,dict) else None), "stroke-linejoin":"round", "stroke-width":str(group.get("tip"))})
        loops = []
        for cut in group_cuts(group, width, height):
            points, bound = trace(cut, tolerance, MAX_POINTS-total)
            total += len(points)
            loops.append([complex(round(p.real,4), round(p.imag,4)) for _, p in points[:-1]])
            rows.append({"group":index,"turns":cut.turns,"segments":len(points)-1,"bound_mm":bound,"closure_mm":abs(points[0][1]-points[-1][1])})
        starts = pen_starts(loops) if pen_order else [0] * len(loops)
        for loop, start in zip(loops, starts):
            coords = " ".join(f"{p.real:.4f},{p.imag:.4f}" for p in loop[start:] + loop[:start])
            ET.SubElement(layer, "path", d=f"M {coords} Z")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True), rows


def publish(outputs):
    """Stage the complete edition and restore existing files on replace failure."""
    with ExitStack() as cleanup:
        # Directory locks serialize cooperating editions with overlapping destinations.
        if os.name == "posix":
            import fcntl
        for parent in sorted({path.parent.resolve() for path, _ in outputs}) if os.name == "posix" else ():
            fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY)
            cleanup.callback(os.close, fd)
            fcntl.flock(fd, fcntl.LOCK_EX)
        staged = []
        for path, data in outputs:
            if path.is_symlink() or (path.exists() and not path.is_file()):
                raise ValueError(f"destination must be a regular file: {path}")
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
                new = Path(temp.name)
                cleanup.callback(new.unlink, missing_ok=True)
                temp.write(data)
            backup = None
            if path.exists():
                # Placing a hard link in a private directory retains the original inode.
                folder = Path(cleanup.enter_context(tempfile.TemporaryDirectory(dir=path.parent)))
                backup = folder / "original"
                os.link(path, backup)
            staged.append((path, new, backup))
        published = []
        try:
            for path, new, backup in staged:
                os.replace(new, path)
                published.append((path, backup))
        except OSError:
            for path, backup in reversed(published):
                if backup is None:
                    path.unlink()
                else:
                    os.replace(backup, path)
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recipe", type=Path)
    parser.add_argument("svg", type=Path)
    parser.add_argument("--pen-order", action="store_true", help="choose a nearby start on each closed loop in drawing order")
    parser.add_argument("--bare", action="store_true", help="omit the paper rectangle")
    parser.add_argument("--report", type=Path, help="write per-cut error bounds, periods and vertex counts")
    args = parser.parse_args()
    try:
        paths = [args.recipe, args.svg] + ([args.report] if args.report else [])
        existing = [p.stat() for p in paths if p.exists()]
        if len({p.resolve() for p in paths}) != len(paths) or len({(s.st_dev, s.st_ino) for s in existing}) != len(existing):
            raise ValueError("paths must be distinct")
        svg, rows = render(json.loads(args.recipe.read_text(encoding="utf-8")), args.bare, args.pen_order)
        outputs = [(args.svg, svg)]
        if args.report:
            outputs.append((args.report, (json.dumps(rows, indent=2)+"\n").encode()))
        publish(outputs)
        print(f"{len(rows)} cuts, {sum(row['segments'] for row in rows)} segments")
    except (ValueError, TypeError, OSError) as err:
        parser.exit(2, f"lathe: {err}\n")


if __name__ == "__main__":
    main()
