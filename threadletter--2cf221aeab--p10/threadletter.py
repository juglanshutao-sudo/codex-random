"""Compile original bitmap letters into a millimetre SVG and reproducible pen score."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import random
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET

from route import maze, tour

DEFAULT_FONT = Path(__file__).with_name("examples") / "alphabet.json"
MARGIN = 7


def read_font(path):
    if path.stat().st_size > 65536:
        raise ValueError("font exceeds 64 KiB")

    def unique(pairs):
        result = {}
        for k, v in pairs:
            if k in result:
                raise ValueError(f"duplicate glyph {k!r}")
            result[k] = v
        return result

    font = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    if not isinstance(font, dict) or not font:
        raise ValueError("font must be a nonempty JSON object")
    for glyph, rows in font.items():
        if len(glyph) != 1 or glyph.isspace() or not glyph.isprintable():
            raise ValueError("glyph keys must be single visible characters")
        if not isinstance(rows, list) or not 1 <= len(rows) <= 32:
            raise ValueError(f"{glyph}: expected 1–32 rows")
        for row in rows:
            if (not isinstance(row, str) or not 1 <= len(row) <= 32 or
                    len(row) != len(rows[0]) or set(row) - set("#.")):
                raise ValueError(f"{glyph}: expected rectangular 1–32 column #/. glyph")
        if not any("#" in row for row in rows):
            raise ValueError(f"empty glyph {glyph!r}")
    return font


def compile_edition(font, text, scale, cycles, pitch, seed):
    if not text.strip() or len(text) > 64:
        raise ValueError("text must have 1–64 characters including at least one glyph")
    if not 1 <= scale <= 8 or not 0 <= cycles <= 1 or not 0.5 <= pitch <= 8:
        raise ValueError("subdivide must be 1–8, cycles 0–1, pitch 0.5–8 mm")
    for char in text:
        if char != " " and char not in font:
            raise ValueError(f"missing glyph {char!r}")
    budget = sum(sum(r.count("#") for r in font[c]) * scale**2 for c in text if c != " ")
    if budget > 15000:
        raise ValueError("edition exceeds 15000 active cells; reduce letters or subdivision")

    rng = random.Random(seed)
    strokes = []
    offset = 0
    height = 0
    for char in text:
        if char == " ":
            offset += 3 * scale
            continue
        rows = font[char]
        cells = {(offset + x * scale + dx, y * scale + dy)
                 for y, row in enumerate(rows) for x, pixel in enumerate(row) if pixel == "#"
                 for dx in range(scale) for dy in range(scale)}
        for origin, edges in maze(cells, cycles, rng):
            points, method = tour(origin, edges)
            strokes.append(dict(glyph=char, method=method, edges=edges, vertices=points))
        offset += len(rows[0]) * scale + scale
        height = max(height, len(rows) * scale)
    size = [round(MARGIN * 2 + n * pitch, 3) for n in (offset - scale, height)]
    return strokes, size


def f(number):
    return f"{number:.3f}".rstrip("0").rstrip(".")


def position_mm(vertex, pitch):
    return tuple(round(MARGIN + value * pitch, 3) for value in vertex)


def dot_end(point, pitch):
    return round(point[0] + pitch / 4, 3), point[1]


def choose_seams(strokes, pitch):
    """Shortest path through ordered candidate sets. Cost is exported mm travel."""
    if len(strokes) < 2:
        return
    candidates = []
    for stroke in strokes:
        # Every occurrence of a vertex is a legal rotation with the same seam cost.
        candidates.append(list(dict.fromkeys(stroke["vertices"])))
    previous_costs = [0.] * len(candidates[0])
    predecessors = []
    for layer in range(1, len(strokes)):
        starts = [position_mm(v, pitch) for v in candidates[layer]]
        ends = [position_mm(v, pitch) for v in candidates[layer - 1]]
        if len(strokes[layer - 1]["vertices"]) == 1:
            ends = [dot_end(ends[0], pitch)]
        costs = []
        parents = []
        for start in starts:
            best_cost = math.inf
            for i, end in enumerate(ends):
                cost = previous_costs[i] + math.dist(end, start)
                if cost < best_cost:
                    best_cost, best_index = cost, i
            costs.append(best_cost)
            parents.append(best_index)
        predecessors.append(parents)
        previous_costs = costs

    index = min(range(len(previous_costs)), key=previous_costs.__getitem__)
    for layer in reversed(range(len(strokes))):
        pts = strokes[layer]["vertices"]
        offset = pts.index(candidates[layer][index])
        if offset:
            strokes[layer]["vertices"] = pts[offset:-1] + pts[:offset + 1]
        if layer:
            index = predecessors[layer - 1][index]


def render(strokes, size, pitch, label):
    svg = ET.Element("svg", {"xmlns":"http://www.w3.org/2000/svg", "width":f(size[0]) + "mm",
                             "height":f(size[1]) + "mm", "viewBox":f"0 0 {f(size[0])} {f(size[1])}"})
    ET.SubElement(svg, "title").text = label
    g = ET.SubElement(svg, "g", {"fill":"none", "stroke":"#173e46",
            "stroke-width":f(pitch * 0.33), "stroke-linecap":"round", "stroke-linejoin":"round"})
    down = up = 0.
    last = None
    for index, s in enumerate(strokes):
        points = [position_mm(v, pitch) for v in s['vertices']]
        if len(points) == 1:
            points.append(dot_end(points[0], pitch))
        down += sum(math.dist(a,b) for a,b in zip(points,points[1:]))
        if last is not None:
            up += math.dist(last,points[0])
        last = points[-1]
        d = "M" + " L".join(f"{f(x)} {f(y)}" for x,y in points)
        ET.SubElement(g,"path",{"id":f"island-{index+1}","d":d})
    return ET.tostring(svg,encoding="utf-8",xml_declaration=True), dict(
        paths=len(strokes), lifts=len(strokes)-1, pen_down_mm=round(down,3),
        between_path_travel_mm=round(up,3), algorithms=dict(Counter(s['method'] for s in strokes)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("text", help="single line, literal spaces advance without ink")
    parser.add_argument("edition", type=Path, help="new edition directory")
    parser.add_argument("--font", type=Path, default=DEFAULT_FONT)
    parser.add_argument("--seed", type=int, default=27)
    parser.add_argument("--subdivide", type=int, default=4)
    parser.add_argument("--cycles", type=float, default=0.18)
    parser.add_argument("--pitch", type=float, default=1.5, help="grid pitch in mm (0.5–8)")
    parser.add_argument("--seams", choices=["shortest", "original"], default="shortest",
                        help="minimize travel by rotating closed paths, or retain their first vertices")
    args = parser.parse_args()
    temp = None
    try:
        if args.edition.exists() or args.edition.is_symlink():
            raise ValueError("edition already exists; choose a new directory")
        font = read_font(args.font)
        strokes, size = compile_edition(font, args.text, args.subdivide, args.cycles, args.pitch, args.seed)
        if args.seams == "shortest":
            choose_seams(strokes, args.pitch)
        svg, metrics = render(strokes,size,args.pitch,args.text)
        score = dict(version=2,seams=args.seams,text=args.text,seed=args.seed,subdivide=args.subdivide,
                     cycles=args.cycles,pitch_mm=args.pitch,margin_mm=MARGIN,size_mm=size,
                     svg_sha256=hashlib.sha256(svg).hexdigest(),metrics=metrics,strokes=strokes)
        temp = Path(tempfile.mkdtemp(prefix=".threadletter-",dir=args.edition.parent))
        (temp/"plate.svg").write_bytes(svg)
        (temp/"score.json").write_text(json.dumps(score,separators=(",",":"))+"\n",encoding="utf-8")
        (temp/"glyphs.json").write_text(json.dumps({c:font[c] for c in args.text if c != " "},
                          ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        temp.rename(args.edition)
        temp = None
        print(json.dumps(metrics))
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f"threadletter: {exc}\n")
    finally:
        if temp is not None:
            shutil.rmtree(temp)


if __name__ == "__main__":
    main()
