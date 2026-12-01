"""Audit single-sample OME-TIFF mappings across a local file set."""
import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass, field
import math
from pathlib import Path
import re
import sys
from tiff_index import FormatError, NS, read_tiff

AXES = "ZTC"
LIMIT = 500_000
COLUMNS = ("image", "z", "t", "c", "status", "file", "ifd", "uuid", "source")


def number(node, name, default=None, minimum=0):
    raw = node.get(name)
    if raw is None and default is not None:
        return default
    if raw is None or not re.fullmatch(r"[0-9]+", raw) or len(raw) > 20 or int(raw) < minimum:
        raise FormatError(f"{name} must be an integer >= {minimum}")
    return int(raw)


class Files:
    def __init__(self, path):
        self.base = path.parent
        self.entry = read_tiff(path)
        self.cache = {path: self.entry}
        self.by_uuid = None

    def open(self, path):
        if path not in self.cache:
            self.cache[path] = read_tiff(path)
        return self.cache[path]

    def relative(self, path):
        return path.relative_to(self.base).as_posix()

    def resolve(self, tag):
        refs = tag.findall(NS + "UUID")
        if not refs:
            return self.entry
        if len(refs) != 1:
            raise FormatError("expected a single UUID reference")
        ref, uid = refs[0], (refs[0].text or "").strip()
        if not uid:
            raise FormatError("empty UUID reference")
        filename = ref.get("FileName")
        if filename is not None:
            path = (self.base / filename).resolve()
            if not filename or Path(filename).is_absolute() or not path.is_relative_to(self.base):
                raise FormatError(f"reference outside local directory: {filename!r}")
            member = self.open(path)
            if member.uuid != uid:
                raise FormatError(f"UUID mismatch for {filename!r}")
            return member
        if self.by_uuid is None:
            self.by_uuid = defaultdict(set)
            if self.entry.uuid:
                self.by_uuid[self.entry.uuid].add(self.entry.path)
            for item in sorted(self.base.iterdir()):
                if item.suffix.lower() not in (".tif", ".tiff") or not item.is_file():
                    continue
                path = item.resolve()
                if not path.is_relative_to(self.base):
                    continue
                try:
                    member = self.open(path)
                except (OSError, FormatError):
                    continue
                if member.uuid:
                    self.by_uuid[member.uuid].add(path)
        matches = self.by_uuid.get(uid, set())
        if len(matches) != 1:
            raise FormatError(f"UUID {uid!r} has {len(matches)} local matches")
        return self.open(next(iter(matches)))


@dataclass
class Grid:
    image: str
    order: str
    sizes: dict
    total: int
    claims: dict = field(default_factory=lambda: defaultdict(list))

    @classmethod
    def parse(cls, image, pixels):
        order = pixels.get("DimensionOrder", "")
        if order[:2] != "XY" or sorted(order[2:]) != sorted(AXES):
            raise FormatError("invalid DimensionOrder")
        sizes = {a: number(pixels, "Size" + a, minimum=1) for a in "XYZTC"}
        channels = pixels.findall(NS + "Channel")
        if any(number(ch, "SamplesPerPixel", 1, 1) != 1 for ch in channels):
            raise FormatError("multi-sample channels are unsupported")
        if channels and len(channels) != sizes["C"]:
            raise FormatError("channel count differs from SizeC")
        return cls(image, order[2:], sizes, math.prod(sizes[a] for a in AXES))

    def start(self, tag):
        stride, position = 1, 0
        for axis in self.order:
            v = number(tag, "First" + axis, 0)
            if v >= self.sizes[axis]:
                raise FormatError(f"First{axis} outside Pixels dimensions")
            position += v * stride
            stride *= self.sizes[axis]
        return position

    def coordinates(self, idx):
        coords = {}
        for axis in self.order:
            idx, coords[axis] = divmod(idx, self.sizes[axis])
        return tuple(coords[a] for a in AXES)


@dataclass
class Claim:
    file: str
    ifd: int
    uuid: str
    source: str
    problem: str


def inventory(path):
    files = Files(path)
    grids, errors, identities = [], [], set()
    pages = Counter()
    total = claim_count = 0
    for index, image in enumerate(files.entry.root.findall(NS + "Image")):
        name = image.get("ID")
        if not name or name in identities:
            raise FormatError(f"missing or duplicate Image ID at Image[{index+1}]")
        identities.add(name)
        pixel_nodes = image.findall(NS + "Pixels")
        if len(pixel_nodes) != 1:
            errors.append(f"{name}: expected one Pixels element")
            continue
        pixels = pixel_nodes[0]
        try:
            grid = Grid.parse(name, pixels)
        except FormatError as err:
            errors.append(f"{name}: {err}")
            continue
        total += grid.total
        if total > LIMIT:
            raise FormatError(f"logical plane count exceeds {LIMIT}")
        grids.append(grid)
        tags = pixels.findall(NS + "TiffData")
        if not tags:
            errors.append(f"{name}: no TiffData")
        for n, tag in enumerate(tags, start=1):
            source = f"{name}/TiffData[{n}]"
            try:
                member = files.resolve(tag)
                start = grid.start(tag)
                ifd = number(tag, "IFD", 0)
                count = number(tag, "PlaneCount", 1 if "IFD" in tag.attrib else len(member.pages))
                if start + count > grid.total and ("PlaneCount" in tag.attrib or "IFD" in tag.attrib):
                    errors.append(f"{source}: run exceeds logical dimensions")
                length = min(count, grid.total - start)
                claim_count += length
                if claim_count > LIMIT:
                    raise FormatError("mapping claim limit exceeded")
                for k in range(length):
                    page = ifd + k
                    problem = ""
                    if page >= len(member.pages):
                        problem = "absent_ifd"
                    elif member.pages[page][2] != 1:
                        problem = "multisample_ifd"
                    elif member.pages[page][:2] != (grid.sizes["X"], grid.sizes["Y"]):
                        problem = "size_mismatch"
                    filename = files.relative(member.path)
                    claim = Claim(filename, page, member.uuid or "", source, problem)
                    grid.claims[start + k].append(claim)
                    pages[(filename, page)] += 1
            except (FormatError, OSError) as err:
                errors.append(f"{source}: {err}")
    if not identities:
        raise FormatError("no Image elements (companion-only headers unsupported)")
    return grids, pages, errors


def rows(grids, pages):
    for grid in grids:
        for index in range(grid.total):
            xyz = grid.coordinates(index)
            claims = grid.claims.get(index, ())
            if not claims:
                yield (grid.image, *xyz, "missing", "", "", "", "")
            for claim in claims:
                problems = []
                if claim.problem:
                    problems.append(claim.problem)
                if len(claims) > 1:
                    problems.append("coordinate_conflict")
                if pages[(claim.file, claim.ifd)] > 1:
                    problems.append("page_conflict")
                yield (grid.image, *xyz, "+".join(problems) or "mapped",
                       claim.file, claim.ifd, claim.uuid, claim.source)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tiff", type=Path, help="entry OME-TIFF file")
    parser.add_argument("--image", help="select an OME Image ID")
    sel = parser.add_mutually_exclusive_group()
    sel.add_argument("--plane", nargs=3, type=int, metavar=("Z", "T", "C"))
    sel.add_argument("--page", nargs=2, metavar=("FILE", "IFD"), help="reverse lookup, with FILE as in CSV")
    args = parser.parse_args(argv)
    if args.page and not re.fullmatch(r"[0-9]+", args.page[1]):
        parser.error("IFD must be a nonnegative integer")
    if args.plane and min(args.plane) < 0:
        parser.error("plane coordinates must be nonnegative")
    try:
        grids, pages, errors = inventory(args.tiff.resolve())
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(COLUMNS)
        counts, hits = Counter(), 0
        for row in rows(grids, pages):
            counts[row[4]] += 1
            if args.image and row[0] != args.image:
                continue
            if args.plane and tuple(args.plane) != row[1:4]:
                continue
            if args.page and (args.page[0], int(args.page[1])) != row[5:7]:
                continue
            writer.writerow(row)
            hits += 1
        for msg in errors:
            print("issue", msg, file=sys.stderr)
        print("all rows", dict(sorted(counts.items())), "selected", hits, file=sys.stderr)
        if not hits and (args.plane or args.page or args.image):
            print("query matched no rows", file=sys.stderr)
            return 1
        return int(bool(errors or any(status != "mapped" for status in counts)))
    except (OSError, FormatError) as err:
        print(f"input error: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
