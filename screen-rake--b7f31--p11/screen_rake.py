"""Screen Rake — turn grayscale plates into physical pen paths."""
import argparse
from dataclasses import asdict, dataclass, field
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageOps

RANKS = tuple(int(f"{n:04b}"[::-1], 2) for n in range(16))
SVG = "http://www.w3.org/2000/svg"
INK = "http://www.inkscape.org/namespaces/inkscape"
ET.register_namespace("", SVG)
ET.register_namespace("inkscape", INK)


@dataclass
class Recipe:
    image: str
    title: str = "Untitled plate"
    format_version: int = 1
    paper_mm: list = field(default_factory=lambda: [160, 120])
    margin_mm: float = 8
    nib_mm: float = 0.36
    spacing_mm: float = 0.8
    angles_deg: list = field(default_factory=lambda: [20, 107, 63])
    sample_mm: float = 0.18
    min_stroke_mm: float = 0.35
    black_point: float = 0
    white_point: float = 255
    gamma: float = 1
    route: str = "short"

    def validate(self):
        def number(name, value, low, high):
            if type(value) not in (float, int) or not math.isfinite(value) or not low <= value <= high:
                raise ValueError(f"{name} must be a finite number in [{low}, {high}]")

        if self.route not in ("scan", "short"):
            raise ValueError("route must be scan or short")
        if type(self.format_version) is not int or self.format_version != 1:
            raise ValueError("unsupported format_version")
        if not isinstance(self.image, str) or not self.image.strip():
            raise ValueError("image must be a nonempty filename")
        if not isinstance(self.title, str) or any(
            not (0x20 <= ord(ch) <= 0xD7FF or 0xE000 <= ord(ch) <= 0xFFFD
                 or 0x10000 <= ord(ch) <= 0x10FFFF) for ch in self.title
        ):
            raise ValueError("title must be XML-compatible text without control characters")
        if not isinstance(self.paper_mm, list) or len(self.paper_mm) != 2:
            raise ValueError("paper_mm requires [width, height]")
        for side in self.paper_mm:
            number("paper_mm", side, 2, 2000)
        number("margin_mm", self.margin_mm, 0, min(self.paper_mm)/2)
        number("nib_mm", self.nib_mm, .03, 10)
        number("spacing_mm", self.spacing_mm, self.nib_mm, 30)
        number("sample_mm", self.sample_mm, .03, 3)
        number("min_stroke_mm", self.min_stroke_mm, .001, 100)
        number("black_point", self.black_point, 0, 254.999)
        number("white_point", self.white_point, self.black_point + 1e-6, 255)
        number("gamma", self.gamma, .1, 8)
        if not isinstance(self.angles_deg, list) or not 1 <= len(self.angles_deg) <= 8:
            raise ValueError("angles_deg requires 1 to 8 distinct directions")
        angles = []
        for angle in self.angles_deg:
            number("angles_deg", angle, -360, 360)
            canonical = angle % 180
            if any(abs((canonical-other+90) % 180-90) < .01 for other in angles):
                raise ValueError("each angle must be distinct modulo 180 degrees")
            angles.append(canonical)
        if min(self.paper_mm) <= 2*self.margin_mm + self.nib_mm:
            raise ValueError("margins and nib consume the page")


def read_plate(path):
    with Image.open(path) as original:
        if original.format not in ("JPEG", "PNG", "PPM", "WEBP"):
            raise ValueError("supported images are JPEG, PNG, PGM/PPM and WebP")
        if original.width * original.height > 32_000_000:
            raise ValueError("image exceeds 32 megapixels")
        im = ImageOps.exif_transpose(original)
        # Pillow expands P5/P2 samples above 8 bits to the full 16-bit
        # range in mode I, including PGM files with maxval < 65535.
        if im.mode.startswith("I;16") or (original.format == "PPM" and im.mode == "I"):
            return np.asarray(im, dtype=float) * (255 / 65535)
        if im.has_transparency_data:
            rgba = im.convert("RGBA")
            im = Image.alpha_composite(Image.new("RGBA", im.size, "white"), rgba)
        return np.asarray(im.convert("L"), dtype=float)


def sample_gray(plate, xs, ys, box):
    left, top, right, bottom = box
    h, w = plate.shape
    x = np.clip((xs-left) * w/(right-left) - .5, 0, w-1)
    y = np.clip((ys-top) * h/(bottom-top) - .5, 0, h-1)
    ix, iy = x.astype(int), y.astype(int)
    ix1, iy1 = np.minimum(ix+1,w-1), np.minimum(iy+1,h-1)
    fx, fy = x-ix, y-iy
    return ((1-fy) * ((1-fx)*plate[iy,ix] + fx*plate[iy,ix1])
            + fy * ((1-fx)*plate[iy1,ix] + fx*plate[iy1,ix1]))


def clip_line(base, direction, rect):
    """Intersect an infinite oriented line with the two slabs of the nib-inset box."""
    lo, hi = -math.inf, math.inf
    for origin, delta, minimum, maximum in zip(base, direction, rect[:2], rect[2:]):
        if abs(delta) < 1e-13:
            if not minimum <= origin <= maximum:
                return None
        else:
            ends = sorted(((minimum-origin)/delta, (maximum-origin)/delta))
            lo, hi = max(lo, ends[0]), min(hi, ends[1])
    return (lo, hi) if hi-lo > 1e-7 else None


def intervals(t, signal):
    """Return uninterrupted regions of signal >= 0, interpolating both crossings."""
    mask = signal >= 0
    if not np.any(mask):
        return []
    flips = np.flatnonzero(mask[:-1] != mask[1:])
    edge = t[flips] + (t[flips+1]-t[flips]) * signal[flips] / (signal[flips]-signal[flips+1])
    bounds = ([t[0]] if mask[0] else []) + edge.tolist() + ([t[-1]] if mask[-1] else [])
    return list(zip(bounds[::2], bounds[1::2]))


def fit_box(shape, recipe):
    height, width = shape
    pw, ph = recipe.paper_mm
    scale = min((pw-2*recipe.margin_mm)/width, (ph-2*recipe.margin_mm)/height)
    w, h = width*scale, height*scale
    if min(w, h) <= recipe.nib_mm:
        raise ValueError("fitted image is narrower than the nib")
    return ((pw-w)/2, (ph-h)/2, (pw+w)/2, (ph+h)/2)


def hatch(plate, recipe):
    recipe.validate()
    box = fit_box(plate.shape, recipe)
    radius = recipe.nib_mm / 2
    rect = tuple(x+radius if i < 2 else x-radius for i, x in enumerate(box))
    area = (rect[2]-rect[0]) * (rect[3]-rect[1])
    n = len(recipe.angles_deg)
    if area*n/(recipe.spacing_mm*recipe.sample_mm) > 80_000_000:
        raise ValueError("over 80 million samples; increase spacing_mm or sample_mm")
    capacity = 1 - (1-recipe.nib_mm/recipe.spacing_mm)**n
    ink_fraction = recipe.nib_mm/recipe.spacing_mm
    layers = []
    for index, angle in enumerate(recipe.angles_deg):
        rad = math.radians(angle % 180)
        dx, dy = math.cos(rad), math.sin(rad)
        nx, ny = -dy, dx
        offsets = [nx*x+ny*y for x in (rect[0],rect[2]) for y in (rect[1],rect[3])]
        phase = .27*index
        first = math.ceil(min(offsets)/recipe.spacing_mm + phase)
        last = math.floor(max(offsets)/recipe.spacing_mm + phase)
        remaining_white = (1-ink_fraction)**index
        paths = []
        if remaining_white > 0:
            for row in range(first, last+1):
                off = (row-phase)*recipe.spacing_mm
                bx, by = nx*off, ny*off
                span = clip_line((bx,by), (dx,dy), rect)
                if span is None:
                    continue
                a, b = span
                ts = np.linspace(a, b, 1 + math.ceil((b-a)/recipe.sample_mm))
                gray = sample_gray(plate, bx+dx*ts, by+dy*ts, box)
                density = np.clip((recipe.white_point-gray)/(recipe.white_point-recipe.black_point),0,1)
                rank = (RANKS[(row+5*index)%16]+.5)/16
                threshold = 1-remaining_white + remaining_white*ink_fraction*rank
                runs = intervals(ts, capacity * density**recipe.gamma - threshold)
                # Alternate directions on successive rows; lift over each white gap.
                if row % 2:
                    runs = [(end, start) for start, end in reversed(runs)]
                for start, end in runs:
                    if abs(end-start) >= recipe.min_stroke_mm:
                        paths.append(tuple(round(v,5) for v in
                                           (bx+dx*start,by+dy*start,bx+dx*end,by+dy*end)))
        layers.append(paths)
    return layers, box


def shorten_route(layers, window=48, passes=3):
    """Bounded 2-opt. A reversed chain is traversed backward pen by pen.
    
    The two links outside that chain are the only lengths that can change.
    Protect pass boundaries, but include their incoming/outgoing travel in cost.
    """
    nonempty = [i for i, layer in enumerate(layers) if layer]
    routed = list(layers)
    for k, layer_id in enumerate(nonempty):
        paths = np.array(routed[layer_id], dtype=float).reshape(-1,2,2)
        before = np.array(routed[nonempty[k-1]][-1][2:]) if k else None
        after = np.array(routed[nonempty[k+1]][0][:2]) if k+1 < len(nonempty) else None
        for _ in range(passes):
            improved = False
            for i in range(len(paths)):
                stop = min(len(paths), i+window)
                block = paths[i:stop]
                prev = paths[i-1,1] if i else before
                old = np.zeros(stop-i)
                new = np.zeros(stop-i)
                if prev is not None:
                    old += math.dist(prev, block[0,0])
                    new += np.hypot(block[:,1,0]-prev[0], block[:,1,1]-prev[1])
                # Compare every possible end j of a reversal starting at i.
                count = min(stop, len(paths)-1) - i
                if count:
                    nxt = paths[i+1:i+1+count,0]
                    diff = block[:count,1] - nxt
                    old[:count] += np.hypot(diff[:,0],diff[:,1])
                    diff = block[0,0] - nxt
                    new[:count] += np.hypot(diff[:,0],diff[:,1])
                if stop == len(paths) and after is not None:
                    old[-1] += math.dist(block[-1,1], after)
                    new[-1] += math.dist(block[0,0], after)
                gain = old-new
                j = int(np.argmax(gain))
                if gain[j] > 1e-7:
                    block[:j+1] = block[:j+1][::-1,::-1].copy()
                    improved = True
            if not improved:
                break
        routed[layer_id] = [tuple(row) for row in paths.reshape(-1,4).tolist()]
    return routed


def make_svg(layers, recipe):
    pw, ph = recipe.paper_mm
    root = ET.Element(f"{{{SVG}}}svg", width=f"{pw:g}mm", height=f"{ph:g}mm",
                      viewBox=f"0 0 {pw:g} {ph:g}")
    ET.SubElement(root, f"{{{SVG}}}title").text = recipe.title
    for i, (angle, paths) in enumerate(zip(recipe.angles_deg, layers), 1):
        group = ET.SubElement(root, f"{{{SVG}}}g", {
            "id":f"pass-{i}", f"{{{INK}}}groupmode":"layer",
            f"{{{INK}}}label":f"{i} | {angle:g} degrees",
            "fill":"none", "stroke":"#000", "stroke-width":str(recipe.nib_mm),
            "stroke-linecap":"round"})
        for x1,y1,x2,y2 in paths:
            ET.SubElement(group, f"{{{SVG}}}path", d=f"M {x1:.5f} {y1:.5f} L {x2:.5f} {y2:.5f}")
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n"


def stats(layers, recipe, box):
    previous = None
    up = down = 0
    for paths in layers:
        for x,y,u,v in paths:
            down += math.hypot(u-x,v-y)
            if previous is not None:
                up += math.dist(previous,(x,y))
            previous = (u,v)
    return {"paths":sum(map(len,layers)), "paths_per_pass":list(map(len,layers)),
            "draw_mm":round(down,3), "between_paths_mm":round(up,3),
            "image_box_mm":[round(v,5) for v in box],
            "modeled_peak_coverage":round(1-(1-recipe.nib_mm/recipe.spacing_mm)**len(layers),5)}


def write_output(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".rake-", delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(data)
            stream.close()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


def render(recipe_path, output):
    data = json.loads(recipe_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("recipe root must be an object")
    recipe = Recipe(**data)
    recipe.validate()
    source = recipe_path.parent / recipe.image
    if output.suffix.lower() != ".svg" or output.resolve() in (source.resolve(),recipe_path.resolve()):
        raise ValueError("output must be a separate .svg file")
    plate = read_plate(source)
    layers, box = hatch(plate, recipe)
    scan = stats(layers, recipe, box)
    if recipe.route == "short":
        layers = shorten_route(layers)
    write_output(output, make_svg(layers, recipe))
    actual = stats(layers, recipe, box)
    actual.update(route=recipe.route, scan_between_paths_mm=scan["between_paths_mm"])
    return actual


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="save an editable plate recipe")
    init.add_argument("image", type=Path)
    init.add_argument("recipe", type=Path)
    draw = commands.add_parser("render", help="create an SVG and print physical path statistics")
    draw.add_argument("recipe", type=Path)
    draw.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "init":
            read_plate(args.image)
            recipe = Recipe(image=os.path.relpath(args.image.resolve(), args.recipe.parent.resolve()),
                            title=args.image.stem)
            with args.recipe.open("x", encoding="utf-8") as stream:
                stream.write(json.dumps(asdict(recipe), indent=2, ensure_ascii=False)+"\n")
        else:
            print(json.dumps(render(args.recipe, args.output), ensure_ascii=False, indent=2))
    except (ValueError, TypeError, OSError, Image.DecompressionBombError) as error:
        parser.exit(2, f"screen-rake: {error}\n")


if __name__ == "__main__":
    main()
