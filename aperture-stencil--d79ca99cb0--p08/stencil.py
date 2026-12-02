#!/usr/bin/env python3
"""Compile and inspect DS9 image-coordinate masks."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

from geometry import Shape


NUM = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", re.ASCII)
SHAPE = re.compile(r"([+-]?)\s*(\w+)\s*(?:\(([^()]*)\)|\s+([^()]+))", re.ASCII)
FRAME = re.compile(r"(?:physical|fk[45]|b1950|j2000|icrs|galactic|ecliptic|linear|detector|amplifier|wcs[a-z]?)")
PROPERTY = re.compile(r'''\{[^}]*\}|"[^"]*"|'[^']*'|(?<!\w)(include|coordsys)\s*=\s*([^\s;]+)''', re.I)
BLOCK = 2880


def inclusion(properties, default):
    for match in PROPERTY.finditer(properties):
        key, value = match.groups()
        if key is None:
            continue
        if key.lower() == "coordsys":
            raise ValueError("use a standalone image coordinate directive")
        if value not in ("0", "1"):
            raise ValueError("include property must be 0 or 1")
        default = value == "1"
    return default


def parse_regions(raw):
    source = raw.decode("utf-8-sig")
    shapes = []
    image = False
    default = True
    for line, raw_line in enumerate(source.splitlines(), 1):
        try:
            content, _, comment = raw_line.partition("#")
            if not content.strip() and re.match(r"\s*composite\s*\(", comment, re.I):
                raise ValueError("unsupported composite region")
            # A global line can contain a literal hex color (e.g. color=#ff0000).
            if re.match(r"^\s*global\s+", raw_line, re.I) and ";" not in raw_line:
                default = inclusion(raw_line, default)
                continue
            statements = [s.strip() for s in content.split(";") if s.strip()]
            for index, statement in enumerate(statements):
                low = statement.lower()
                if low == "image":
                    image = True
                    continue
                if FRAME.fullmatch(low) or low.startswith("tile "):
                    raise ValueError(f"unsupported coordinate frame {statement!r}; export in image coordinates")
                if not image:
                    raise ValueError("explicit image frame required; the DS9 default is physical")
                match = SHAPE.fullmatch(statement)
                if not match:
                    raise ValueError(f"invalid or unsupported statement {statement!r}")
                sign, name, parens, bare = match.groups()
                body = (parens if parens is not None else bare).strip()
                tokens = [p.strip() for p in body.split(",")] if "," in body else body.split()
                if not tokens or any(not NUM.fullmatch(t) for t in tokens):
                    raise ValueError("expected plain pixel numbers and an angle in degrees")
                args = tuple(map(float, tokens))
                name = name.lower()
                if name in ("ellipse", "box") and len(args) == 4:
                    args += (0.0,)
                prop = inclusion(comment, default) if index == len(statements) - 1 else default
                include = sign == "+" if sign else prop
                shapes.append(Shape(name, args, include, line))
        except ValueError as exc:
            raise ValueError(f"line {line}: {exc}") from exc
    if not shapes:
        raise ValueError("no area regions in input")
    return shapes


def fits_header(width, height):
    fields = (("SIMPLE", "T"), ("BITPIX", 8), ("NAXIS", 2), ("NAXIS1", width), ("NAXIS2", height))
    cards = [f"{key:<8}= {value:>20}".ljust(80) for key, value in fields]
    cards += ["COMMENT 1 = selected; 0 = outside. First array row is image y=1.".ljust(80),
              "END".ljust(80)]
    return "".join(cards).ljust(BLOCK).encode("ascii")


def raster(shapes, width, height, dest):
    bounds = [s.bounds(width, height) for s in shapes]
    hits = [0] * len(shapes)
    from_field = not any(s.include for s in shapes)
    base_count = cut_count = kept_count = 0
    dest.write(fits_header(width, height))
    for y in range(1, height + 1):
        base = bytearray([int(from_field)]) * width
        cut = bytearray(width)
        for i, (shape, (x0, x1, y0, y1)) in enumerate(zip(shapes, bounds)):
            if y0 <= y <= y1:
                target = base if shape.include else cut
                for x in range(x0, x1 + 1):
                    if shape.contains(x, y):
                        target[x - 1] = 1
                        hits[i] += 1
        row = bytes(a & (1 - b) for a, b in zip(base, cut))
        base_count += base.count(1)
        cut_count += cut.count(1)
        kept_count += row.count(1)
        dest.write(row)
    dest.write(bytes((-(width * height)) % BLOCK))
    return {
        "schema": "aperture-stencil/1", "frame": "image", "sampling": "integer centers, closed edges",
        "width": width, "height": height, "base": "whole image" if from_field else "include union",
        "base_pixels": base_count, "exclude_union_pixels": cut_count,
        "removed_from_base_pixels": base_count - kept_count, "selected_pixels": kept_count,
        "selected_area_pixel2": kept_count,
        "shapes": [{"line": s.line, "operation": "include" if s.include else "exclude",
                    "kind": s.name, "parameters": list(s.args), "centers_in_frame": count,
                    "unclipped_analytic_area_pixel2": s.area} for s, count in zip(shapes, hits)]
    }


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def compile_edition(args):
    if args.width <= 0 or args.height <= 0 or args.width * args.height > 2**31 - 1:
        raise ValueError("dimensions must be positive and total pixels must fit a signed 32-bit count")
    output = args.output
    if os.path.lexists(output):
        raise ValueError(f"edition already exists: {output}")
    raw = args.regions.read_bytes()
    shapes = parse_regions(raw)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix=".aperture-") as stage:
        folder = Path(stage)
        (folder / "source.reg").write_bytes(raw)
        mask = folder / "mask.fits"
        with mask.open("wb") as dest:
            audit = raster(shapes, args.width, args.height, dest)
        audit["source_sha256"] = hashlib.sha256(raw).hexdigest()
        audit["fits_sha256"] = digest(mask)
        (folder / "audit.json").write_text(json.dumps(audit, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        folder.rename(output)
    print(f"{output}: {audit['selected_pixels']}/{args.width * args.height} centers selected; "
          f"{audit['removed_from_base_pixels']} removed from base")


def probe(args):
    folder = args.edition
    audit = json.loads((folder / "audit.json").read_text(encoding="utf-8"))
    if not isinstance(audit, dict) or audit.get("schema") != "aperture-stencil/1":
        raise ValueError("invalid edition audit schema")
    mask = folder / "mask.fits"
    raw = (folder / "source.reg").read_bytes()
    if digest(mask) != audit.get("fits_sha256") or hashlib.sha256(raw).hexdigest() != audit.get("source_sha256"):
        raise ValueError("edition integrity check failed: mask or region source changed")
    width, height = audit.get("width"), audit.get("height")
    if type(width) is not int or type(height) is not int or min(width, height) < 1:
        raise ValueError("invalid dimensions in audit")
    if not (1 <= args.x <= width and 1 <= args.y <= height):
        raise ValueError(f"pixel outside image: x=1..{width}, y=1..{height}")
    with mask.open("rb") as handle:
        if handle.read(BLOCK) != fits_header(width, height):
            raise ValueError("audit dimensions disagree with FITS header")
        handle.seek(BLOCK + (args.y - 1) * width + args.x - 1)
        value = handle.read(1)
    if value not in (b"\0", b"\1"):
        raise ValueError("invalid mask pixel")
    matches = [{"line": s.line, "operation": "include" if s.include else "exclude", "kind": s.name}
               for s in parse_regions(raw) if s.contains(args.x, args.y)]
    print(json.dumps({"x": args.x, "y": args.y, "selected": value == b"\1", "matches": matches}))


def main():
    parser = argparse.ArgumentParser(description="Inspect DS9 image-coordinate apertures on a 1-based grid.")
    commands = parser.add_subparsers(dest="command", required=True)
    compile_cmd = commands.add_parser("compile", help="create an edition containing a FITS mask, source and JSON audit")
    compile_cmd.add_argument("regions", type=Path, help="UTF-8 DS9 image region file")
    compile_cmd.add_argument("--width", type=int, required=True)
    compile_cmd.add_argument("--height", type=int, required=True)
    compile_cmd.add_argument("--output", type=Path, required=True, help="new edition directory under an existing parent")
    inspect = commands.add_parser("probe", help="explain one pixel from a saved edition")
    inspect.add_argument("edition", type=Path)
    inspect.add_argument("x", type=int)
    inspect.add_argument("y", type=int)
    args = parser.parse_args()
    try:
        (compile_edition if args.command == "compile" else probe)(args)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"aperture-stencil: {exc}\n")


if __name__ == "__main__":
    main()
