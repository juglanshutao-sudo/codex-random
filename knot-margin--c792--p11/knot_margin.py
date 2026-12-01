"""Generate physical-size SVG maze borders and registered transparent answer layers."""
import argparse
from collections import deque
from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
import tempfile
import random
import re
import xml.etree.ElementTree as ET

PAPERS = {"a5": (148, 210), "a4": (210, 297), "letter": (215.9, 279.4)}
EDGES = ("top", "right", "bottom", "left")
INK = "#24342e"
ANSWER = "#a24525"
SVG = "http://www.w3.org/2000/svg"


def fmt(number):
    return f"{number:.4f}".rstrip("0").rstrip(".") or "0"


def paper(value):
    if value.lower() in PAPERS:
        return PAPERS[value.lower()]
    size = re.fullmatch(r"(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)", value.lower())
    if not size:
        raise argparse.ArgumentTypeError("use a5, a4, letter, or WIDTHxHEIGHT in mm")
    return tuple(map(float, size.groups()))


@dataclass(frozen=True)
class Sheet:
    width: float
    height: float
    inset: float = 8
    band: float = 18
    lanes: int = 4
    weight: float = .45
    direction: str = "cw"
    edge: str = "top"

    def __post_init__(self):
        if not all(math.isfinite(v) for v in (self.width, self.height, self.band, self.inset, self.weight)):
            raise ValueError("dimensions must be finite")
        if not (40 <= self.width <= 800 and 40 <= self.height <= 800):
            raise ValueError("each paper edge must be 40 to 800 mm")
        if not (self.inset >= 4 and self.band > 0 and 2 <= self.lanes <= 16 and .2 <= self.weight <= 2):
            raise ValueError("use inset ≥ 4 mm, positive band, 2–16 lanes and weight 0.2–2 mm")
        if self.direction not in ("cw", "ccw") or self.edge not in EDGES:
            raise ValueError("invalid winding direction or entrance edge")
        inner = min(self.width, self.height) - 2 * (self.inset + self.band)
        if inner < 12 or self.pitch < 2:
            raise ValueError("leave a 12 mm center and at least 2 mm per lane")
        x, y = self.divisions
        inner_x = self.width - 2 * (self.inset + self.band)
        inner_y = self.height - 2 * (self.inset + self.band)
        if min(inner_x / x, inner_y / y, self.pitch) / math.sqrt(2) - self.weight < 1:
            raise ValueError("narrowest passage has less than 1 mm clear width; reduce lanes, band or wall weight")

    @property
    def pitch(self):
        return self.band / self.lanes

    @property
    def divisions(self):
        return tuple(max(4, round((length - 2 * self.inset - self.band) / self.pitch))
                     for length in (self.width, self.height))

    @property
    def period(self):
        x, y = self.divisions
        return 2 * (x + y)

    @property
    def seam(self):
        x, y = self.divisions
        clockwise = (x//2, x+y//2, x+y+x//2, 2*x+y+y//2)[EDGES.index(self.edge)]
        return (clockwise if self.direction == "cw" else -clockwise) % self.period

    def point(self, u, depth):
        """Project from the periodic strip to a nested rectangle; y grows down."""
        x_count, y_count = self.divisions
        u = (u if self.direction == "cw" else -u) % self.period
        left = top = self.inset + self.pitch * depth
        right, bottom = self.width-left, self.height-top
        corners = ((left, top), (right, top), (right, bottom), (left, bottom), (left, top))
        for i, count in enumerate((x_count, y_count, x_count, y_count)):
            if u < count:
                a, b = corners[i:i+2]
                t = u / count
                return (a[0] + (b[0]-a[0])*t, a[1] + (b[1]-a[1])*t)
            u -= count
        raise ArithmeticError("angular coordinate escaped rectangle")


class Maze:
    def __init__(self, sheet, seed):
        if re.search(r"[^\x09\x0a\x0d\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]", seed):
            raise ValueError("seed contains a character forbidden in XML")
        self.sheet, self.seed = sheet, seed
        n = sheet.period
        self.start, self.finish = (sheet.seam, 0), ((sheet.seam-1) % n, sheet.lanes-1)
        self.passages = {self.start: set()}
        stack = [self.start]
        rng = random.Random(seed)
        while stack:
            current = stack[-1]
            col, lane = current
            neighbors = []
            if col != sheet.seam:
                neighbors.append(((col-1) % n, lane))
            if (col+1) % n != sheet.seam:
                neighbors.append(((col+1) % n, lane))
            if lane:
                neighbors.append((col, lane-1))
            if lane < sheet.lanes-1:
                neighbors.append((col, lane+1))
            possible = [neighbor for neighbor in neighbors if neighbor not in self.passages]
            if not possible:
                stack.pop()
                continue
            chosen = rng.choice(possible)
            self.passages[current].add(chosen)
            self.passages[chosen] = {current}
            stack.append(chosen)

    def solve(self):
        parents = {self.start: None}
        queue = deque([self.start])
        while queue:
            cell = queue.popleft()
            if cell == self.finish:
                break
            for other in self.passages[cell]:
                if other not in parents:
                    parents[other] = cell
                    queue.append(other)
        path = []
        current = self.finish
        while current is not None:
            path.append(current)
            current = parents[current]
        return path[::-1]

    def walls(self):
        s = self.sheet
        for col in range(s.period):
            for lane in range(s.lanes):
                cell = (col, lane)
                if ((col-1) % s.period, lane) not in self.passages[cell]:
                    yield s.point(col, lane), s.point(col, lane+1)
                if (col, lane-1) not in self.passages[cell] and cell != self.start:
                    yield s.point(col, lane), s.point(col+1, lane)
                if lane == s.lanes-1 and cell != self.finish:
                    yield s.point(col, lane+1), s.point(col+1, lane+1)

    def trace(self):
        s = self.sheet
        route = self.solve()
        yield s.point(self.start[0]+.5, 0)
        for i, (col, lane) in enumerate(route):
            yield s.point(col+.5, lane+.5)
            if i+1 < len(route):
                other_col, other_lane = route[i+1]
                if col != other_col:
                    # Traversing a face at its midpoint follows the miter at a corner.
                    forward = (col+1) % s.period == other_col
                    yield s.point(col+int(forward), lane+.5)
        yield s.point(self.finish[0]+.5, s.lanes)


def coords(point):
    return ",".join(fmt(v) for v in point)


def document(maze, layer):
    s = maze.sheet
    root = ET.Element("svg", xmlns=SVG, width=fmt(s.width)+"mm", height=fmt(s.height)+"mm",
                      viewBox=f"0 0 {fmt(s.width)} {fmt(s.height)}", version="1.1")
    ET.SubElement(root, "title").text = f"Knot Margin · {layer}"
    ET.SubElement(root, "desc").text = (f"Seed {maze.seed}. {s.lanes} lanes, {s.edge} entrance, {s.direction} winding. "
                                        "Enter at the filled triangle and reach the open circle.")
    if layer != "overlay":
        walls = ET.SubElement(root, "g", id="walls", fill="none", stroke=INK)
        walls.set("stroke-width", fmt(s.weight))
        walls.set("stroke-linecap", "round")
        ET.SubElement(walls, "path", d=" ".join("M"+coords(a)+"L"+coords(b) for a,b in maze.walls()))
        marks = ET.SubElement(root, "g", id="gates")
        inset_normal = ((0,1), (-1,0), (0,-1), (1,0))[EDGES.index(s.edge)]
        nx, ny = inset_normal
        p = s.point(maze.start[0]+.5, 0)
        tip = (p[0]-.45*nx, p[1]-.45*ny)
        back = (p[0]-2.65*nx, p[1]-2.65*ny)
        wings = [(back[0]+a*ny, back[1]-a*nx) for a in (-1.05,1.05)]
        ET.SubElement(marks, "polygon", points=" ".join(map(coords, [tip,*wings])), fill=INK)
        end = s.point(maze.finish[0]+.5, s.lanes)
        ET.SubElement(marks, "circle", cx=fmt(end[0]+1.8*nx), cy=fmt(end[1]+1.8*ny),
                      r=".8", fill="none", stroke=INK, attrib={"stroke-width":".35"})
    if layer != "border":
        path = ET.SubElement(root, "polyline", id="solution", points=" ".join(map(coords,maze.trace())),
                             fill="none", stroke=ANSWER)
        path.set("stroke-width", fmt(min(.72, s.pitch*.18)))
        path.set("stroke-linejoin","round")
        path.set("stroke-linecap","round")
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n"


def publish_edition(output, files):
    """Expose the complete directory at once and protect existing print editions."""
    if output.exists() or output.is_symlink():
        raise ValueError(f"{output} already exists; choose a new edition folder")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".knot-margin-", dir=output.parent) as scratch:
        staged = Path(scratch) / "edition"
        staged.mkdir()
        for name, data in files.items():
            (staged / name).write_bytes(data)
        # POSIX cannot replace a populated directory. If another exporter wins
        # the race at this name, its entire edition remains intact.
        staged.rename(output)


RECIPE_FORMAT = "knot-margin/1"


def recipe_data(sheet, seed):
    return {"format": RECIPE_FORMAT, **asdict(sheet), "seed": seed}


def load_recipe(path):
    settings = recipe_data(Sheet(*PAPERS["a5"]), "linden")
    if path is None:
        return settings
    with path.open(encoding="utf-8") as source:
        data = json.load(source)
    if not isinstance(data, dict) or data.get("format") != RECIPE_FORMAT:
        raise ValueError(f"recipe must use format {RECIPE_FORMAT}")
    if set(data) != set(settings):
        raise ValueError(f"recipe fields must be {', '.join(settings)}")
    for name in ("width","height","inset","band","weight"):
        if type(data[name]) not in (int,float):
            raise ValueError(f"recipe {name} must be a number")
    if type(data["lanes"]) is not int:
        raise ValueError("recipe lanes must be an integer")
    if any(not isinstance(data[name], str) for name in ("direction","edge","seed")):
        raise ValueError("recipe direction, edge and seed must be text")
    return data


def calibration(sheet):
    w,h = sheet.width, sheet.height
    root = ET.Element("svg", xmlns=SVG, width=fmt(w)+"mm", height=fmt(h)+"mm",
                      viewBox=f"0 0 {fmt(w)} {fmt(h)}")
    ET.SubElement(root,"title").text="Knot Margin · print scale check"
    left,top = (w-20)/2, (h-20)/2
    def label(y, size, words):
        node=ET.SubElement(root,"text",x=fmt(w/2),y=fmt(y),fill=INK,
                           attrib={"text-anchor":"middle","font-size":str(size),"font-family":"serif"})
        node.text=words
    label(top-4,3,"20 mm × 20 mm")
    marks = [f"M{coords((left+20,top))}H{fmt(left)}V{fmt(top+20)}"]
    for tick in range(21):
        length = 2 if tick%5==0 else .85
        marks.extend((f"M{coords((left+tick,top))}v{fmt(length)}",
                      f"M{coords((left,top+tick))}h{fmt(length)}"))
    ET.SubElement(root,"path",id="rulers",d=" ".join(marks),fill="none",stroke=INK,
                  attrib={"stroke-width":".22"})
    label(top+25,1.8,"Print at 100% · measure between end ticks")
    ET.indent(root)
    return ET.tostring(root,encoding="utf-8",xml_declaration=True)+b"\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, argument_default=argparse.SUPPRESS)
    parser.add_argument("output", type=Path, help="new directory for the complete edition")
    parser.add_argument("--recipe", type=Path, help="reopen edition.json; explicit switches override its fields")
    parser.add_argument("--page", type=paper, help="a5 (default), a4, letter, or WIDTHxHEIGHT in mm")
    parser.add_argument("--inset", type=float, help="trim edge to outside wall, mm (default 8)")
    parser.add_argument("--band", type=float, help="width of maze border, mm (default 18)")
    parser.add_argument("--lanes", type=int, help="number of nested lanes (default 4)")
    parser.add_argument("--weight", type=float, help="wall stroke width, mm (default 0.45)")
    parser.add_argument("--edge", choices=EDGES, help="page edge to enter (default top)")
    parser.add_argument("--direction", choices=("cw","ccw"),help="winding (default cw)")
    parser.add_argument("--seed", help="text seed (default linden)")
    options = vars(parser.parse_args())
    output = options.pop("output")
    try:
        settings = load_recipe(options.pop("recipe", None))
        settings.pop("format")
        if "page" in options:
            settings["width"],settings["height"] = options.pop("page")
        settings.update(options)
        seed = settings.pop("seed")
        sheet = Sheet(**settings)
        maze = Maze(sheet, seed)
        files = {layer+".svg": document(maze, layer) for layer in ("border","overlay","proof")}
        files["edition.json"] = (json.dumps(recipe_data(sheet,seed), ensure_ascii=False,indent=2)+"\n").encode("utf-8")
        files["calibration.svg"] = calibration(sheet)
        publish_edition(output, files)
    except (ValueError, OSError, OverflowError) as error:
        parser.exit(2, f"knot-margin: {error}\n")
    print(f"{fmt(sheet.width)} × {fmt(sheet.height)} mm | {len(maze.passages)} cells | "
          f"{len(maze.solve())} cells on route | {output}")


if __name__ == "__main__":
    main()
