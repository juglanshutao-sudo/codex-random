#!/usr/bin/env python3
"""Sprigtrace • deterministic, source-mapped L-system compiler."""
import argparse
from collections import Counter
from dataclasses import asdict, dataclass, field
from html import escape
import json
import math
from pathlib import Path
import re
import sys
import tempfile
import textwrap


MAX_SOURCE = 65_536
MAX_TERMINALS = 150_000
MAX_VISITS = 1_000_000
MAX_DEPTH = 64


class Problem(ValueError):
    """A diagnostic suitable for terminal output."""


@dataclass(frozen=True)
class Word:
    name: str
    value: str
    line: int
    column: int

    def site(self, index):
        return f"{self.line}:{self.column + index}"


@dataclass
class Grammar:
    axiom: Word
    rules: dict
    angle: float
    step: float
    heading: float


def parse(text):
    values = {}
    rules = {}
    for line_no, line in enumerate(text.splitlines(), 1):
        content = line.partition("#")[0].rstrip()
        if not content.strip():
            continue
        rule = re.fullmatch(r"[ \t]*rule[ \t]+([A-Za-z])[ \t]*->[ \t]*(\S*)", content)
        directive = re.fullmatch(r"[ \t]*(axiom|angle|step|heading)[ \t]+(\S+)", content)
        if rule:
            name, body = rule.groups()
            if name in rules:
                raise Problem(f"{line_no}:{rule.start(1)+1}: duplicate rule {name} (first on line {rules[name].line})")
            target = rules
            col = rule.start(2) + 1
        elif directive:
            name, body = directive.groups()
            if name in values:
                raise Problem(f"{line_no}:{directive.start(1)+1}: duplicate {name}")
            target = values
            col = directive.start(2) + 1
        else:
            start = len(content) - len(content.lstrip()) + 1
            raise Problem(f"{line_no}:{start}: invalid directive or syntax; expected axiom, angle, step, heading or rule X -> word")
        if rule or name == "axiom":
            bad = re.search(r"[^A-Za-z+\-\[\]]", body)
            if bad:
                raise Problem(f"{line_no}:{col+bad.start()}: unsupported symbol {bad.group()!r}")
            target[name] = Word(name, body, line_no, col)
        else:
            try:
                num = float(body)
            except ValueError:
                raise Problem(f"{line_no}:{col}: invalid number {body!r}") from None
            low, high = (1e-6, 1e6) if name == "step" else (-360, 360)
            if not low <= num <= high:
                raise Problem(f"{line_no}:{col}: {name} must be within [{low:g}, {high:g}]")
            values[name] = num
    if "axiom" not in values:
        raise Problem("1:1: missing axiom")
    return Grammar(values["axiom"], rules, values.get("angle", 25), values.get("step", 1), values.get("heading", 90))


def estimate(grammar, depth, limit):
    """Terminals and visited rewrite-tree nodes, saturated independently."""
    if not 0 <= depth <= MAX_DEPTH or not 1 <= limit <= MAX_TERMINALS:
        raise Problem(f"depth must be 0..{MAX_DEPTH} and limit must be 1..{MAX_TERMINALS}")
    counts = {symbol: Counter(word.value) for symbol, word in grammar.rules.items()}

    def total(word_counts, previous, overhead):
        terminals, visits = 0, overhead
        for symbol, frequency in word_counts.items():
            leaf_count, node_count = previous.get(symbol, (1, 1))
            terminals += frequency * leaf_count
            visits += frequency * node_count
        return min(terminals, limit + 1), min(visits, MAX_VISITS + 1)

    previous = {}
    for _ in range(depth):
        previous = {symbol: total(body, previous, 1) for symbol, body in counts.items()}
    terminals, visits = total(Counter(grammar.axiom.value), previous, 0)
    where = grammar.axiom.site(0)
    if terminals > limit:
        raise Problem(f"{where}: expansion exceeds {limit} final symbols at depth {depth}")
    if visits > MAX_VISITS:
        raise Problem(f"{where}: expansion exceeds {MAX_VISITS} symbol visits at depth {depth}")
    return terminals, visits


@dataclass
class Frame:
    word: Word
    offset: int = 0


@dataclass
class Stroke:
    start: tuple
    end: tuple
    level: int
    site: str


@dataclass
class Drawing:
    strokes: list = field(default_factory=list)
    trace: list = field(default_factory=list)
    position: tuple = (0., 0.)
    heading: float = 90
    terminals: int = 0
    visits: int = 0
    max_branch: int = 0

    def bounds(self):
        if not self.strokes:
            return (0., 0., 0., 0.)
        x0, y0 = self.strokes[0].start
        x1, y1 = x0, y0
        for s in self.strokes:
            for x, y in (s.start, s.end):
                x0, y0, x1, y1 = min(x0,x), min(y0,y), max(x1,x), max(y1,y)
        return x0, y0, x1, y1


def lineage(frames):
    hops = []
    for generation, frame in enumerate(frames):
        i = frame.offset - 1
        word = frame.word
        hops.append(dict(generation=generation, production=word.name, symbol=word.value[i],
                         line=word.line, column=word.column+i, offset=i))
    return hops


def symbols(grammar, depth):
    frames = [Frame(grammar.axiom)]
    while frames:
        frame = frames[-1]
        i = frame.offset
        if i == len(frame.word.value):
            frames.pop()
            continue
        char = frame.word.value[i]
        frame.offset += 1
        if len(frames) <= depth and char in grammar.rules:
            frames.append(Frame(grammar.rules[char]))
        else:
            yield char, frames, frame.word, i


def draw(grammar, depth, limit=100_000, stroke=None):
    if stroke is not None and stroke < 1:
        raise Problem("stroke numbers start at 1")
    terminals, visits = estimate(grammar, depth, limit)
    drawing = Drawing(terminals=terminals, visits=visits)
    saved = []
    pos = (0., 0.)
    heading = grammar.heading % 360
    for char, frames, word, i in symbols(grammar, depth):
        if char in ("F", "f"):
            phi = math.radians(heading)
            dest = (pos[0] + grammar.step * math.cos(phi), pos[1] + grammar.step * math.sin(phi))
            if char == "F":
                drawing.strokes.append(Stroke(pos, dest, len(saved), word.site(i)))
                if stroke == len(drawing.strokes):
                    drawing.trace = lineage(frames)
            pos = dest
        elif char in ("+", "-"):
            heading = (heading + (grammar.angle if char == "+" else -grammar.angle)) % 360
        elif char == "[":
            saved.append((pos, heading, word.site(i)))
            drawing.max_branch = max(drawing.max_branch, len(saved))
        elif char == "]":
            if not saved:
                raise Problem(f"{word.site(i)}: closing bracket has no open branch at depth {depth}")
            pos, heading, _ = saved.pop()
    if saved:
        raise Problem(f"{saved[-1][2]}: unclosed branch in final stream at depth {depth}")
    if stroke is not None and stroke > len(drawing.strokes):
        raise Problem(f"stroke {stroke} is outside drawing of {len(drawing.strokes)} strokes")
    drawing.position = pos
    drawing.heading = heading
    return drawing


COLORS = ("#264735", "#35553e", "#486944", "#5d7947", "#73894b", "#82934a")


def plate_transform(drawing):
    x0, y0, x1, y1 = drawing.bounds()
    scale = min(708/(x1-x0) if x1>x0+1e-14 else float("inf"),
                482/(y1-y0) if y1>y0+1e-14 else float("inf"))
    if not math.isfinite(scale):
        scale = 1.
    def paper(pos):
        return (400 + (pos[0]-(x0+x1)/2)*scale, 373 - (pos[1]-(y0+y1)/2)*scale)
    return paper


def coordinate_hit(drawing, point, radius):
    x, y = point
    if not (0 <= x <= 800 and 0 <= y <= 700):
        raise Problem("plate coordinates must be inside the 800 × 700 viewBox")
    if not 0 <= radius <= 1100:
        raise Problem("pick radius must be within 0..1100 plate units")
    if not drawing.strokes:
        raise Problem("no strokes to pick in this drawing")

    paper = plate_transform(drawing)
    distances = []
    for record in drawing.strokes:
        # Measure the quantized line actually serialized to SVG.
        ax, ay = (round(v, 5) for v in paper(record.start))
        bx, by = (round(v, 5) for v in paper(record.end))
        dx, dy = bx-ax, by-ay
        squared = dx*dx + dy*dy
        along = ((x-ax)*dx + (y-ay)*dy)/squared if squared else 0.
        t = max(0., min(1., along))
        distances.append(math.hypot(x-(ax+t*dx), y-(ay+t*dy)))
    nearest = min(distances)
    epsilon = 1e-8
    if nearest > radius + epsilon:
        raise Problem(f"no stroke within {radius:g} plate units; nearest centerline is {nearest:.5g} units away")
    ties = [n for n, dist in enumerate(distances, 1) if abs(dist-nearest) <= epsilon]
    return dict(point=list(point), radius=radius, distance=nearest, ties=ties, selected=ties[-1])


def trace_number(grammar, depth, number):
    # Only replay the bounded prefix to the chosen stroke, without rebuilding any geometry.
    count = 0
    for char, frames, _, _ in symbols(grammar, depth):
        if char == "F":
            count += 1
            if count == number:
                return lineage(frames)
    raise AssertionError("validated stroke missing from deterministic replay")


def svg(drawing, title, depth, selected):
    x0, y0, x1, y1 = drawing.bounds()
    paper = plate_transform(drawing)
    # File names may contain XML control characters or undecodable bytes on POSIX.
    title = " ".join("".join(c if c.isprintable() else " " for c in title).split()) or "Untitled"
    rows = textwrap.wrap(title, width=28, max_lines=2, placeholder="…")
    longest = max(map(len, rows))
    size = min(32 if len(rows) == 2 else 40, int(710 / (1.3 * longest)))
    label = escape(rows[0]) if len(rows) == 1 else "".join(
        f'<tspan x="36" y="{y}">{escape(row)}</tspan>' for y, row in zip((80, 110), rows)
    )
    title = escape(title)
    count = len(drawing.strokes)
    selected_mark = f"   /   STROKE {selected}" if selected else ""
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 700" width="800" height="700" role="img" aria-labelledby="title desc">',
        '<meta xmlns="http://www.w3.org/1999/xhtml" name="viewport" content="width=device-width, initial-scale=1"/>',
        f'<title id="title">{title} · Sprigtrace</title>',
        f'<desc id="desc">Generation {depth}, {count} strokes. Ink grades show levels of nested branches. {selected_mark}</desc>',
        '<rect width="800" height="700" fill="#f5f1e5"/>',
        '<g fill="#334c3a" font-family="monospace" font-size="12" letter-spacing="1.5">',
        '<text x="36" y="35">SPRIGTRACE</text>',
        f'<text x="764" y="35" text-anchor="end">GENERATION {depth:02d}</text></g>',
        '<path d="M36 49H764 M36 643H764" stroke="#acb19a" fill="none"/>',
        f'<text x="36" y="98" fill="#243d32" font-family="Georgia,serif" font-size="{size}">{label}</text>',
        '<g fill="none" stroke-linecap="round">',
    ]
    focus = ""
    for number, record in enumerate(drawing.strokes, 1):
        a, b = paper(record.start), paper(record.end)
        points = f"{a[0]:.5f},{a[1]:.5f} {b[0]:.5f},{b[1]:.5f}"
        ink = COLORS[min(record.level, len(COLORS)-1)]
        width = min(4.4, max(.85, 2.8*(.80**min(record.level,10))))
        lines.append(f'<polyline id="stroke-{number}" data-source="{record.site}" points="{points}" stroke="{ink}" stroke-width="{width:.2f}"/>')
        if selected == number:
            # Paint a separate overlay so later, coincident strokes cannot hide the selection.
            cx, cy = (a[0]+b[0])/2, (a[1]+b[1])/2
            focus = f'<path d="M{a[0]:.5f} {a[1]:.5f} L{b[0]:.5f} {b[1]:.5f}" stroke="#bd4c2a" stroke-width="3.2"/><circle cx="{cx:.5f}" cy="{cy:.5f}" r="7" stroke="#bd4c2a" stroke-width="1.6"/>'
    picker_script = Path(__file__).with_name("picker.js").read_text(encoding="utf-8")
    lines.extend([focus, '</g>', '<g id="ink-stats" fill="#394a3b" font-family="monospace" font-size="12">',
                  f'<text x="36" y="673">{count:,} STROKES   /   {drawing.max_branch} BRANCH LEVELS</text>',
                  f'<text x="764" y="673" text-anchor="end">{x1-x0:.3g} × {y1-y0:.3g} UNITS{selected_mark}</text></g>', '''<g id="picker" visibility="hidden" font-family="monospace" fill="#75432e">
<g id="pick-cursor" visibility="hidden" pointer-events="none" stroke="#923718" fill="none" stroke-width="1.4">
<path d="M-10 0H-3 M3 0H10 M0 -10V-3 M0 3V10"/><circle r="2"/></g>
<text id="pick-readout" role="status" aria-live="polite" x="400" y="634" text-anchor="middle" font-size="14">Pick a stroke for --at</text></g>
<style>
:root { max-width: 100%; height: auto; }
@media screen and (max-width: 600px) {
  :root[data-picker-ready] #ink-stats { transform: translateY(-42px); }
  :root[data-picker-ready] #pick-readout { font-size: 32px; transform: translateY(44px); }
}
@media screen and (max-width: 400px) {
  :root[data-picker-ready] #pick-readout { font-size: 40px; }
}
</style>''',
                  f'<script><![CDATA[{picker_script}]]></script>', '</svg>'])
    return "\n".join(lines) + "\n"


def report(drawing, depth, selected):
    bounds = drawing.bounds()
    data = dict(generation=depth, strokes=len(drawing.strokes), terminals=drawing.terminals,
                visits=drawing.visits, max_branch=drawing.max_branch, bounds=bounds,
                dimensions=(bounds[2]-bounds[0], bounds[3]-bounds[1]),
                final_position=drawing.position, final_heading=drawing.heading)
    if selected is not None:
        data["selection"] = dict(number=selected, **asdict(drawing.strokes[selected-1]),
                                 ancestry=drawing.trace)
    return data


def publish(dest, contents):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile("w", dir=dest.parent, delete=False,
                                         encoding="utf-8", newline="\n") as file:
            temporary = Path(file.name)
            file.write(contents)
        temporary.replace(dest)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, epilog="Reports JSON on stdout. A failed compile preserves the previous SVG.")
    parser.add_argument("grammar", type=Path, help="UTF-8 source file")
    parser.add_argument("-d", "--depth", type=int, required=True, help="parallel rewrite generations, 0..64")
    parser.add_argument("-o", "--output", type=Path, help="publish an SVG specimen plate")
    selection_group = parser.add_mutually_exclusive_group()
    selection_group.add_argument("--at", type=float, metavar=("X","Y"), nargs=2, help="trace nearest drawn centerline at SVG viewBox coordinates")
    parser.add_argument("--radius", type=float, help="maximum pick distance in plate units with --at (default 6)")
    selection_group.add_argument("--stroke", type=int, help="trace a 1-based stroke and mark it on the plate")
    parser.add_argument("--limit", type=int, default=100_000, help="maximum final symbols, default 100000, ceiling 150000")
    args = parser.parse_args(argv)
    try:
        if args.radius is not None and args.at is None:
            raise Problem("--radius requires --at X Y")
        if args.output and args.output.resolve() == args.grammar.resolve():
            raise Problem("choose an output path different from the grammar")
        with args.grammar.open("rb") as source:
            raw = source.read(MAX_SOURCE+1)
        if len(raw) > MAX_SOURCE:
            raise Problem(f"source exceeds {MAX_SOURCE} bytes")
        grammar = parse(raw.decode("utf-8"))
        result = draw(grammar, args.depth, args.limit, args.stroke)
        selected = args.stroke
        hit = None
        if args.at is not None:
            hit = coordinate_hit(result, args.at, 6 if args.radius is None else args.radius)
            selected = hit["selected"]
            result.trace = trace_number(grammar, args.depth, selected)
        if args.output:
            title = args.grammar.stem.replace("-", " ").replace("_", " ").title()
            publish(args.output, svg(result, title, args.depth, selected))
        data = report(result, args.depth, selected)
        if hit is not None:
            data["hit"] = hit
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return 0
    except (Problem, OSError, UnicodeError) as exc:
        print(f"{args.grammar}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
