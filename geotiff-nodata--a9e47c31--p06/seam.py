"""Merge aligned ESRI ASCII Grid tiles and record the source of each cell."""
import argparse
import csv
import hashlib
import json
import os
import re
import sys
import tempfile
from contextlib import ExitStack
from dataclasses import dataclass
from decimal import Decimal, localcontext
from itertools import chain
from operator import itemgetter
from pathlib import Path


NUMBER = re.compile(rb"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?\Z")
KEYS = {b"ncols", b"nrows", b"xllcorner", b"yllcorner", b"xllcenter",
        b"yllcenter", b"cellsize", b"nodata_value"}


class GridError(ValueError):
    pass


def number(token, location, coordinate=False):
    if len(token) > 512 or not NUMBER.fullmatch(token):
        raise GridError(f"{location}: expected a finite decimal, got {token[:40]!r}")
    try:
        value = Decimal(token.decode("ascii"))
    except ArithmeticError as exc:
        raise GridError(f"{location}: decimal is out of range") from exc
    if not value:
        return Decimal(0)
    # Ignore insignificant trailing zeros when checking representability. Check
    # bounds before normalizing so context rounding can never change a value.
    digits = value.as_tuple()
    significant = len(digits.digits)
    while significant > 1 and digits.digits[significant-1] == 0:
        significant -= 1
    last_place = digits.exponent + len(digits.digits) - significant
    if coordinate:
        valid = value.adjusted() <= 150 and last_place >= -128
    else:
        valid = significant <= 48 and value.adjusted() <= 111 and last_place >= -64
    if not valid:
        raise GridError(f"{location}: number outside supported decimal range")
    return value.normalize()


def fmt(value):
    value = value.normalize()
    if value.adjusted() >= 20 or value.adjusted() <= -12:
        return str(value)
    return format(value, "f")


@dataclass
class Geometry:
    width: int
    height: int
    x: Decimal
    y: Decimal
    size: Decimal

    @property
    def north(self):
        return self.y + self.height * self.size

    def header(self, missing):
        return (f"ncols {self.width}\nnrows {self.height}\nxllcorner {fmt(self.x)}\n"
                f"yllcorner {fmt(self.y)}\ncellsize {fmt(self.size)}\nNODATA_value {missing}\n")


def checksum(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def projection(path):
    matches = [p for p in path.parent.iterdir()
               if p.suffix.lower() == ".prj" and p.stem == path.stem]
    if len(matches) > 1:
        raise GridError(f"{path}: multiple projection sidecars")
    if not matches:
        return None
    raw = matches[0].read_bytes()
    if not raw.strip():
        raise GridError(f"{matches[0]}: empty projection")
    return raw


class Tile:
    def __init__(self, path, stack):
        self.path = path
        file = stack.enter_context(path.open("rb"))
        self.digest = hashlib.sha256()
        lines = self.hashed_lines(file)
        headers = {}
        first_data = []
        for fields in lines:
            key = fields[0].lower()
            if key not in KEYS:
                first_data = fields
                break
            if len(fields) != 2 or key in headers:
                raise GridError(f"{path}: malformed or repeated header {key!r}")
            headers[key] = fields[1]
        self.tokens = chain(first_data, chain.from_iterable(lines))
        if not {b"ncols", b"nrows", b"cellsize"} <= headers.keys():
            raise GridError(f"{path}: missing dimensions or cellsize")
        corner = {b"xllcorner", b"yllcorner"}
        center = {b"xllcenter", b"yllcenter"}
        keys = headers.keys() & (corner | center)
        if keys not in (corner, center):
            raise GridError(f"{path}: expected a matched corner or center origin")
        self.form = "center" if keys == center else "corner"

        def field(key):
            return number(headers[key], f"{path} {key.decode()}", coordinate=key.startswith((b"xll", b"yll")))

        dimensions = []
        for key in (b"ncols", b"nrows"):
            raw = headers[key]
            if not re.fullmatch(rb"[+]?[0-9]{1,12}", raw) or int(raw) <= 0:
                raise GridError(f"{path}: {key.decode()} must be a positive integer")
            dimensions.append(int(raw))
        size = field(b"cellsize")
        if size <= 0:
            raise GridError(f"{path}: cellsize must be positive")
        shift = size / 2 if self.form == "center" else Decimal(0)
        x = field(f"xll{self.form}".encode()) - shift
        y = field(f"yll{self.form}".encode()) - shift
        # The normalized corner must be readable as a future input.
        x = number(fmt(x).encode(), f"{path} normalized x", coordinate=True)
        y = number(fmt(y).encode(), f"{path} normalized y", coordinate=True)
        self.geom = Geometry(*dimensions, x, y, size)
        self.nodata = number(headers.get(b"nodata_value", b"-9999"), f"{path} NoData")
        self.prj = projection(path)

    def hashed_lines(self, file):
        for raw in file:
            self.digest.update(raw)
            fields = raw.split()
            if fields:
                yield fields

    def row(self, row_index):
        for col in range(self.geom.width):
            token = next(self.tokens, None)
            if token is None:
                raise GridError(f"{self.path}: missing value at source row {row_index}, column {col}")
            value = number(token, self.path)
            yield None if value == self.nodata else value

    def finish(self):
        if next(self.tokens, None) is not None:
            raise GridError(f"{self.path}: too many cell values for declared dimensions")


def whole_steps(distance, size, path):
    steps, remainder = divmod(distance, size)
    if remainder:
        raise GridError(f"{path}: origin is off lattice by a fractional cell")
    return int(steps)


def layout(tiles, limit):
    size = tiles[0].geom.size
    reference = tiles[0].prj
    xmin = min(t.geom.x for t in tiles)
    ymin = min(t.geom.y for t in tiles)
    width = height = 0
    offsets = []
    for tile in tiles:
        geom = tile.geom
        if geom.size != size:
            raise GridError(f"{tile.path}: cellsize differs from the first input")
        if tile.prj != reference:
            raise GridError(f"{tile.path}: projection presence or content differs from the first input")
        x = whole_steps(geom.x - xmin, size, tile.path)
        y = whole_steps(geom.y - ymin, size, tile.path)
        width = max(width, x + geom.width)
        height = max(height, y + geom.height)
        offsets.append((x,y))
    if width * height > limit:
        raise GridError(f"output has {width} × {height} cells, exceeding --max-cells {limit}")
    starts = [(x, height - y - t.geom.height) for t,(x,y) in zip(tiles,offsets)]
    return Geometry(width,height,xmin,ymin,size), starts


def select(values, policy):
    if policy == "last":
        return values[-1]
    if policy == "max":
        return max(values,key=itemgetter(1))
    if policy == "min":
        return min(values,key=itemgetter(1))
    return values[0]


def render(folder, tiles, policy, missing, limit):
    geom, starts = layout(tiles, limit)
    stats = dict(valid_cells=0, missing_cells=0, overlap_cells=0, conflict_cells=0)
    with ExitStack() as io:
        rasters = []
        for name, sentinel in [("dem",fmt(missing)),("source","0"),("coverage","-1")]:
            out = io.enter_context((folder/f"{name}.asc").open("w", encoding="ascii", newline="\n"))
            out.write(geom.header(sentinel))
            rasters.append(out)
            if tiles[0].prj is not None:
                (folder/f"{name}.prj").write_bytes(tiles[0].prj)
        audit = csv.writer(io.enter_context((folder/"conflicts.csv").open("w", newline="", encoding="utf8")))
        audit.writerow(["row","column","x_center","y_center","winner_id","observations"])
        for row in range(geom.height):
            candidates = [[] for _ in range(geom.width)]
            for source_id,(tile,(left,top)) in enumerate(zip(tiles,starts),1):
                if top <= row < top + tile.geom.height:
                    for col,value in enumerate(tile.row(row-top),left):
                        if value is not None:
                            candidates[col].append((source_id,value))
            heights, winners, counts = [], [], []
            for col, values in enumerate(candidates):
                counts.append(str(len(values)))
                if not values:
                    stats["missing_cells"] += 1
                    heights.append(fmt(missing))
                    winners.append("0")
                    continue
                stats["valid_cells"] += 1
                stats["overlap_cells"] += len(values) > 1
                winner, height = select(values,policy)
                if any(value != height for _,value in values):
                    stats["conflict_cells"] += 1
                    if policy == "strict":
                        raise GridError(f"disagreement at output row {row}, column {col}: {values}")
                    xc = geom.x + (Decimal(col) + Decimal("0.5")) * geom.size
                    yc = geom.north - (Decimal(row) + Decimal("0.5")) * geom.size
                    observations = json.dumps([[i,fmt(v)] for i,v in values],separators=(",",":"))
                    audit.writerow([row,col,fmt(xc),fmt(yc),winner,observations])
                if height == missing:
                    raise GridError(f"output NoData equals valid elevation at row {row}, column {col}; "
                                    "choose another --nodata")
                heights.append(fmt(height))
                winners.append(str(winner))
            for grid, fields in zip(rasters, [heights,winners,counts]):
                grid.write(" ".join(fields)+"\n")
    sources = []
    for idx,(tile, (left,top)) in enumerate(zip(tiles,starts),1):
        tile.finish()
        sources.append(dict(id=idx, name=tile.path.name, sha256=tile.digest.hexdigest(),
                            origin=tile.form, nodata=fmt(tile.nodata), left_column=left, top_row=top,
                            width=tile.geom.width, height=tile.geom.height))
    files = {p.name: checksum(p) for p in sorted(folder.iterdir())}
    manifest = dict(schema=2, files_sha256=files, policy=policy, nodata=fmt(missing), sources=sources, stats=stats,
                    width=geom.width, height=geom.height, cellsize=fmt(geom.size),
                    xllcorner=fmt(geom.x), yllcorner=fmt(geom.y),
                    projection="provided" if tiles[0].prj is not None else "unspecified")
    (folder/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf8")
    return stats


def merge(paths, target, policy, missing, limit):
    if target.exists() or target.is_symlink():
        raise GridError(f"{target}: output exists, choose a new directory")
    if len(set(path.resolve() for path in paths)) != len(paths):
        raise GridError("input file listed more than once")
    with localcontext() as ctx, ExitStack() as stack:
        ctx.prec = 384
        tiles = [Tile(path,stack) for path in paths]
        with tempfile.TemporaryDirectory(dir=target.parent,prefix=".seam-") as scratch:
            bundle = Path(scratch)/"bundle"
            bundle.mkdir()
            stats = render(bundle,tiles,policy,number(missing.encode(), "output NoData"),limit)
            os.rename(bundle,target)
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tiles",nargs="+",type=Path,help="input .asc tiles in precedence order")
    parser.add_argument("-o","--output",required=True,type=Path,help="new bundle directory")
    parser.add_argument("--policy",choices=["strict","first","last","min","max"],default="strict")
    parser.add_argument("--nodata",default="-9999",help="numeric NoData for output DEM")
    parser.add_argument("--max-cells",type=int,default=20_000_000,help="maximum output footprint")
    args = parser.parse_args()
    try:
        stats = merge(args.tiles,args.output,args.policy,args.nodata,args.max_cells)
    except (OSError, GridError) as exc:
        parser.exit(2, f"seam: {exc}\n")
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
