"""Draw a source-mapped SVG from Line Foundry JSON using only the standard library."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

SVG = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG)


def add(parent, tag, content=None, **attrs):
    node = ET.SubElement(parent, f"{{{SVG}}}{tag}", {k: str(v) for k, v in attrs.items()})
    node.text = content
    return node


def positions(line):
    raw = line["source"]
    start = line["span"][0]
    kind = line["break"]
    if kind == "space":
        raw = raw.rstrip(" ")
    if kind == "hard":
        raw = raw[:-2] if raw.endswith("\r\n") else raw[:-1]
    flexible = set(line["glue_offsets"])
    pen = Fraction()
    for i, char in enumerate(raw):
        offset = start + i
        if char == "\u00ad":
            if kind != "soft" or i != len(raw) - 1:
                continue
            char = "-"
        width = Fraction(line["each_glue_quarters"]) if offset in flexible else Fraction(4)
        yield char, offset, pen, width, offset in flexible
        pen += width


def px(quarters):
    return f"{float(quarters * 3):.6f}".rstrip("0").rstrip(".") or "0"


def render(report, engine):
    layout = report.get(engine)
    if not layout or layout["status"] != "ok":
        raise ValueError(f"{engine} has no feasible layout in this report")
    target = 4 * report["policy"]["width"]
    left = 26
    sheet_width = max(416, left * 2 + target * 3)
    height = 108 + 56 * len(layout["lines"])
    svg = ET.Element(f"{{{SVG}}}svg", {"viewBox": f"0 0 {sheet_width} {height}",
                                      "width": str(sheet_width), "height": str(height),
                                      "role": "img", "aria-labelledby": "title desc"})
    add(svg, "title", f"Line Foundry | {engine} layout proof", id="title")
    add(svg, "desc", "Blue marks show flexible spaces. The vertical line marks the target width. "
                     "Each row includes source offsets and its break cost.", id="desc")
    add(svg, "rect", width=sheet_width, height=height, fill="#faf8f1")
    label = {"font-family": "sans-serif", "fill": "#243539"}
    add(svg, "text", f"{engine.capitalize()}  /  {len(layout['lines'])} lines  /  cost {layout['total_cost']}",
        x=left, y=35, **{"font-size": 20, **label})
    add(svg, "text", f"{target // 4} cells    |    Blue: elastic spaces    |    Rule: column edge",
        x=left, y=58, **{"font-size": 13, **label})
    for number, line in enumerate(layout["lines"]):
        y = 92 + number * 56
        lo, hi = line["span"]
        row = add(svg, "g", **{"data-span": f"{lo}:{hi}"})
        add(row, "line", x1=left + target * 3, x2=left + target * 3, y1=y-18, y2=y+6, stroke="#c2aba1")
        add(row, "title", f"source[{lo}:{hi}] = {ascii(line['source'])}")
        for ch, off, x, width, elastic in positions(line):
            xpos = px(x + Fraction(left, 3))
            meta = {"data-source": off, "data-x-quarters": str(x), "data-width-quarters": str(width)}
            if elastic:
                add(row, "rect", x=xpos, y=y+2, width=px(width), height=3, fill="#58a6ad", **meta)
            elif ch not in (" ", "\u00a0"):
                add(row, "text", ch, x=xpos, y=y, fill="#152b30",
                    **{"font-family": "monospace", "font-size": 19, "textLength": 12,
                       "lengthAdjust": "spacingAndGlyphs", **meta})
        add(row, "text", f"source [{lo}, {hi})   /   {line['break']}   /   cost {line['line_cost']}"
            f"   /   adjust {line['adjustment_quarters']}/4 cells", x=left, y=y+23,
            **{"font-size": 12, **label})
    return ET.tostring(svg, encoding="unicode")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("report", help="foundry.py --json output, or - for stdin")
    cli.add_argument("--layout", choices=["optimal", "greedy", "exact"], default="optimal")
    args = cli.parse_args()
    try:
        data = sys.stdin.read() if args.report == "-" else Path(args.report).read_text(encoding="utf-8")
        print(render(json.loads(data), args.layout))
        return 0
    except (KeyError, TypeError, ValueError, OSError) as exc:
        print(f"proof error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
