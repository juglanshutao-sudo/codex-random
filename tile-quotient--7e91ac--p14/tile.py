"""Classify fixed-color toroidal tiles under translations and grid isometries."""
import argparse
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path


# Matrices act on (x, y) from the source to the destination. Rows grow down.
MATRICES = {
    "id": (1, 0, 0, 1), "r180": (-1, 0, 0, -1),
    "flip-x": (-1, 0, 0, 1), "flip-y": (1, 0, 0, -1),
    "r90": (0, -1, 1, 0), "r270": (0, 1, -1, 0),
    "diag": (0, 1, 1, 0), "anti": (0, -1, -1, 0),
}


@dataclass(frozen=True)
class Motion:
    op: str
    dx: int
    dy: int


def read_tile(path):
    lines = path.read_text(encoding="utf-8").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return normalize(lines, str(path))


def normalize(lines, path="tile"):
    if not isinstance(lines, (list, tuple)) or not all(isinstance(r, str) for r in lines):
        raise ValueError(f"{path}: expected a list or tuple of text rows")
    if not lines or not lines[0]:
        raise ValueError(f"{path}: tile needs at least one cell")
    w, h = len(lines[0]), len(lines)
    if max(w, h) > 64 or w * h > 1600:
        raise ValueError(f"{path}: limit 64 on each side and 1600 cells")
    for row, line in enumerate(lines, 1):
        if len(line) != w:
            raise ValueError(f"{path}: row {row} has {len(line)} cells, expected {w}")
        if any(not '!' <= char <= '~' for char in line):
            raise ValueError(f"{path}: row {row} needs printable ASCII colors without spaces")
    return tuple(lines)


def orientations(w, h):
    """One linear part per permutation; translations are all distinct."""
    unique = {}
    legal = list(MATRICES) if w == h else list(MATRICES)[:4]
    for op in legal:
        a, b, c, d = MATRICES[op]
        signature = (a % w, b % w, c % h, d % h)
        unique.setdefault(signature, op)
    return legal, list(unique.values())


def orient(tile, op):
    w, h = len(tile[0]), len(tile)
    a, b, c, d = MATRICES[op]
    rows = [[""] * w for _ in range(h)]
    for y, row in enumerate(tile):
        for x, color in enumerate(row):
            rows[(c*x + d*y) % h][(a*x + b*y) % w] = color
    return tuple("".join(row) for row in rows)


def images(tile):
    w, h = len(tile[0]), len(tile)
    for op in orientations(w, h)[1]:
        base = orient(tile, op)
        for dx in range(w):
            rolled = tuple(row[-dx:] + row[:-dx] for row in base) if dx else base
            for dy in range(h):
                yield Motion(op, dx, dy), rolled[-dy:] + rolled[:-dy] if dy else rolled


def apply(tile, motion):
    tile = normalize(tile)
    w, h = len(tile[0]), len(tile)
    if not isinstance(motion.op, str) or motion.op not in orientations(w, h)[0]:
        raise ValueError("orientation is unavailable for this shape")
    if type(motion.dx) is not int or type(motion.dy) is not int:
        raise ValueError("dx and dy must be integers")
    if not 0 <= motion.dx < w or not 0 <= motion.dy < h:
        raise ValueError("offsets must be residues: 0 <= dx < width, 0 <= dy < height")
    rows = orient(tile, motion.op)
    return tuple(row[-motion.dx:] + row[:-motion.dx] if motion.dx else row
                 for row in (rows[-motion.dy:] + rows[:-motion.dy] if motion.dy else rows))


def analyze(tile):
    tile = normalize(tile)
    w, h = len(tile[0]), len(tile)
    legal, independent = orientations(w, h)
    stabilizer = []
    best = None
    for motion, values in images(tile):
        if values == tile:
            stabilizer.append(asdict(motion))
        if best is None or values < best:
            best, to_best = values, motion
    group = len(independent) * w * h
    return {"shape": [w, h], "canonical": list(best), "to_canonical": asdict(to_best),
            "orientations": independent, "formal_motion_count": len(legal)*w*h,
            "group_order": group, "orbit_size": group // len(stabilizer),
            "stabilizer_order": len(stabilizer), "stabilizer": stabilizer}


def compare(left, right):
    left, right = normalize(left), normalize(right)
    shape_a, shape_b = [len(left[0]), len(left)], [len(right[0]), len(right)]
    if shape_a != shape_b:
        return {"equivalent": False, "reason": "shape", "left_shape": shape_a, "right_shape": shape_b}
    first = None
    for motion, values in images(left):
        if first is None or values < first:
            first = values
        if values == right:
            return {"equivalent": True, "witness": asdict(motion)}
    a = list(first)
    b = list(min(values for _, values in images(right)))
    for y, (arow, brow) in enumerate(zip(a, b)):
        for x, (av, bv) in enumerate(zip(arow, brow)):
            if av != bv:
                return {"equivalent": False, "reason": "canonical", "left_canonical": a,
                        "right_canonical": b, "first_difference": {"x": x, "y": y, "left": av, "right": bv}}
    raise RuntimeError("equal canonical forms without a transporting motion")


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate JSON field in report")
    return obj


def verify(left, right, report):
    left, right = normalize(left), normalize(right)
    if not isinstance(report, dict) or type(report.get("equivalent")) is not bool:
        raise ValueError("expected a comparison report with Boolean equivalent")
    if not report["equivalent"]:
        expected = compare(left, right)
        return json.dumps(report, sort_keys=True) == json.dumps(expected, sort_keys=True)
    if set(report) != {"equivalent", "witness"}:
        raise ValueError("unexpected fields in equivalence certificate")
    witness = report.get("witness")
    if not isinstance(witness, dict) or set(witness) != {"op", "dx", "dy"}:
        raise ValueError("expected witness with op, dx and dy")
    return apply(left, Motion(**witness)) == right


def count_classes(width, height, colors):
    """Burnside cycle histogram over distinct cell permutations."""
    if any(type(i) is not int for i in (width, height, colors)):
        raise ValueError("dimensions and palette size must be integers")
    if not (1 <= width <= 64 and 1 <= height <= 64 and width*height <= 1600 and 1 <= colors <= 94):
        raise ValueError("use positive dimensions within the tile limits and 1–94 colors")
    size = width * height
    hist = {}
    for op in orientations(width, height)[1]:
        a, b, c, d = MATRICES[op]
        for dx in range(width):
            for dy in range(height):
                seen = bytearray(size)
                cycles = 0
                for start in range(size):
                    if seen[start]:
                        continue
                    cycles += 1
                    i = start
                    while not seen[i]:
                        seen[i] = 1
                        y, x = divmod(i, width)
                        i = ((c*x + d*y + dy) % height)*width + (a*x + b*y + dx) % width
                hist[cycles] = hist.get(cycles, 0) + 1
    group_order = sum(hist.values())
    quotient, remainder = divmod(sum(count * colors**cycles for cycles, count in hist.items()), group_order)
    if remainder:
        raise ArithmeticError("Burnside sum was not divisible by group order")
    return dict(width=width, height=height, colors=colors, group_order=group_order,
                cycle_histogram=dict(sorted(hist.items())), classes=quotient)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command, help_text in [("analyze", "canonical form and every distinct symmetry"),
                               ("compare", "produce an equivalence or difference certificate"),
                               ("verify", "check a comparison certificate against its inputs"),
                               ("apply", "replay a source-to-destination motion as a tile")]:
        p = commands.add_parser(command, help=help_text)
        p.add_argument("tile", type=Path)
        if command in {"compare", "verify"}:
            p.add_argument("other", type=Path)
        if command == "verify":
            p.add_argument("report", type=Path)
        if command == "apply":
            p.add_argument("op", choices=MATRICES)
            p.add_argument("dx", type=int)
            p.add_argument("dy", type=int)
    count = commands.add_parser("count", help="count all tile classes for a fixed palette")
    for key in ("width", "height", "colors"):
        count.add_argument(key, type=int)
    args = parser.parse_args()
    try:
        if args.command == "count":
            print(json.dumps(count_classes(args.width, args.height, args.colors), indent=2))
            return 0
        left = read_tile(args.tile)
        if args.command == "apply":
            print("\n".join(apply(left, Motion(args.op, args.dx, args.dy))))
            return 0
        if args.command == "analyze":
            report = analyze(left)
        else:
            right = read_tile(args.other)
            if args.command == "compare":
                report = compare(left, right)
            else:
                data = json.loads(args.report.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
                valid = verify(left, right, data)
                print(json.dumps({"verified": valid}))
                return 0 if valid else 1
        print(json.dumps(report, indent=2))
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f"tile-quotient: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
