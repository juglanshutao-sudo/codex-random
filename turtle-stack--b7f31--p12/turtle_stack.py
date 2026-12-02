#!/usr/bin/env python3
"""Turtle Stack · compile, replay and explain affine drawings."""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
import xml.etree.ElementTree as ET

from geometry import bounds
from interpreter import MAX_SOURCE, ProgramError, compile_source, display, explain, number, verified_trace


def fmt(value):
    return str(int(value)) if value == int(value) else repr(value)


def svg(scene):
    w, h = map(fmt, scene["canvas"])
    root = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width=w, height=h, viewBox=f"0 0 {w} {h}")
    for layer in scene["paths"]:
        commands = []
        for op, *points in layer["segments"]:
            commands.append(" ".join([op, *(fmt(n) for pair in points for n in pair)]))
        path = ET.SubElement(root, "path", {"data-name":layer["name"], "fill":layer["fill"],
            "fill-rule":"evenodd", "stroke":layer["stroke"], "stroke-width":fmt(layer["width"]),
            "stroke-linejoin":"round", "stroke-linecap":"round", "d":" ".join(commands)})
        ET.SubElement(path, "title").text = layer["name"]
    ET.indent(root)
    return ET.tostring(root, encoding="unicode")


def render(doc, form, step=None):
    events = doc["events"]
    if step is not None:
        if not 1 <= step <= len(events):
            raise ProgramError(f"step must be in 1..{len(events)}")
        events = events[:step]
    if form == "trace":
        return json.dumps(doc, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    if form == "steps":
        return "\n".join(f'{e["step"]:4}  L{e["line"]:<4}  {e["op"]:<10}  stack={e["depth"]}  '
                         f'origin={e["origin"] or "-"}  calls={e["calls"]}' for e in events)
    if form == "bounds":
        return json.dumps(bounds(events), ensure_ascii=False, indent=2, allow_nan=False)
    scene = display(events)
    if form == "paths":
        return json.dumps(scene, ensure_ascii=False, indent=2, allow_nan=False)
    return svg(scene)


def read_input(name, limit):
    if name == "-":
        data = sys.stdin.buffer.read(limit + 1)
    else:
        with open(name, "rb") as handle:
            data = handle.read(limit + 1)
    if len(data) > limit:
        raise ProgramError(f"input exceeds {limit} bytes")
    return data.decode("utf-8")


def write_output(value, output, source):
    value += "\n"
    if output == "-":
        sys.stdout.write(value)
        return
    dest = Path(output)
    if source != "-" and dest.resolve() == Path(source).resolve():
        raise ProgramError("input and output must be different files")
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False, mode="w", encoding="utf-8", newline="\n") as fp:
            tmp = Path(fp.name)
            fp.write(value)
        os.replace(tmp, dest)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    for command, help_text in (("run", "read a .tstk program"), ("replay", "verify and replay a trace"),
                               ("explain", "trace one step's active coordinate transforms")):
        sub = subs.add_parser(command, help=help_text)
        sub.add_argument("input", help="UTF-8 input file or - for stdin")
        sub.add_argument("-o", "--output", default="-", help="output file (default stdout)")
        if command == "explain":
            sub.add_argument("--step", type=int, required=True)
            probes = sub.add_mutually_exclusive_group()
            probes.add_argument("--point", type=number, nargs=2, metavar=("X","Y"), help="local to device")
            probes.add_argument("--device-point", type=number, nargs=2, metavar=("X","Y"), help="device to local, including singular preimages")
        else:
            formats = ["svg", "paths", "steps", "bounds"]
            if command == "run":
                formats.append("trace")
            else:
                sub.add_argument("--step", type=int, help="inclusive execution step")
            sub.add_argument("--format", choices=formats, default="svg")
    opts = parser.parse_args(argv)
    try:
        if opts.command == "run":
            doc = compile_source(read_input(opts.input, MAX_SOURCE))
        else:
            doc = verified_trace(read_input(opts.input, 32 * 1024**2))
        if opts.command == "explain":
            if not 1 <= opts.step <= len(doc["events"]):
                raise ProgramError(f"step must be in 1..{len(doc['events'])}")
            value = json.dumps(explain(doc["events"], opts.step, opts.point, opts.device_point), ensure_ascii=False, indent=2)
        else:
            value = render(doc, opts.format, getattr(opts, "step", None))
        write_output(value, opts.output, opts.input)
        return 0
    except (ValueError, OSError, RecursionError) as exc:
        print(f"turtle-stack: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
