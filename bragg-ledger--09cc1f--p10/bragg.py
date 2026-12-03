"""Bragg Ledger. Coordinates in JSON use fractions of the conventional cell."""
import argparse
import cmath
import csv
import json
import math
import sys
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import product
from pathlib import Path

TRANSLATIONS = {
    "P": ((0, 0, 0),),
    "I": ((0, 0, 0), (2, 2, 2)),
    "F": ((0, 0, 0), (0, 2, 2), (2, 0, 2), (2, 2, 0)),
}
ROOTS = ((1, 0), (0, 1), (-1, 0), (0, -1))
NAMES = ("1", "i", "-1", "-i")


def rational(value):
    if type(value) not in (str, int):
        raise ValueError("use an integer or a quoted rational number, e.g. \"1/4\"")
    return Q(value)


def quarters(position):
    if not isinstance(position, list) or len(position) != 3:
        raise ValueError("xyz requires three fractional coordinates")
    converted = [4 * rational(axis) for axis in position]
    if any(axis.denominator != 1 for axis in converted):
        raise ValueError("coordinates must be multiples of 1/4")
    return tuple(int(axis) % 4 for axis in converted)


@dataclass(frozen=True)
class Cell:
    lattice: str
    sites: tuple

    @property
    def scale(self):
        return len(TRANSLATIONS[self.lattice]) * sum(abs(w) for _, w in self.sites)

    @classmethod
    def from_json(cls, model, overrides=()):
        if not isinstance(model, dict) or model.get("lattice") not in ("P", "I", "F"):
            raise ValueError("lattice must be P, I or F")
        basis = model.get("basis")
        if not isinstance(basis, list) or not basis:
            raise ValueError("basis must be a nonempty array")
        sites = []
        for atom in basis:
            if not isinstance(atom, dict) or not {"xyz", "weight"} <= atom.keys():
                raise ValueError("each basis site needs xyz and weight")
            sites.append((quarters(atom["xyz"]), rational(atom["weight"])))
        for item in overrides:
            index, value = item.split("=", 1)
            index = int(index) - 1
            if not 0 <= index < len(sites):
                raise ValueError("site index is outside the basis (starts at 1)")
            sites[index] = sites[index][0], rational(value)
        cell = cls(model["lattice"], tuple(sites))
        if not cell.scale:
            raise ValueError("at least one nonzero weight is needed for normalization")
        return cell


def phase(g, r):
    return sum(a * b for a, b in zip(g, r)) % 4


def terms(g, sites):
    for position, weight in sites:
        residue = phase(g, position)
        x, y = ROOTS[residue]
        yield position, weight, residue, weight * x, weight * y


def amplitude(g, sites):
    x = y = 0
    for _, _, _, re, im in terms(g, sites):
        x += re
        y += im
    return x, y


def multiply(a, b):
    return a[0] * b[0] - a[1] * b[1], a[0] * b[1] + a[1] * b[0]


def factors(cell, g):
    lattice = amplitude(g, ((r, 1) for r in TRANSLATIONS[cell.lattice]))
    basis = amplitude(g, cell.sites)
    return lattice, basis, multiply(lattice, basis)


def category(lattice, basis):
    if lattice == (0, 0):
        return "lattice-zero"
    return "basis-zero" if basis == (0, 0) else "allowed"


def direct_float(cell, g):
    """Expanded atom list; scaled before converting weights to binary64."""
    scale = cell.scale
    total = 0j
    for translation in TRANSLATIONS[cell.lattice]:
        for site, weight in cell.sites:
            # Whole-cell translations and ±4 in an index have period one in turns.
            turns = sum((n % 4) * ((x + t) % 4) for n, x, t in zip(g, site, translation)) / 4
            total += float(weight / scale) * cmath.exp(2j * math.pi * turns)
    return total


def reflections(limit):
    for g in product(range(-limit, limit + 1), repeat=3):
        if any(g):
            yield g


def record(cell, g, threshold):
    lattice, basis, f = factors(cell, g)
    intensity = sum(x*x for x in f)
    ratio = intensity / cell.scale**2
    numerical = direct_float(cell, g)
    binary_ratio = abs(numerical)**2
    return dict(h=g[0], k=g[1], l=g[2], lattice_re=lattice[0], lattice_im=lattice[1],
                basis_re=basis[0], basis_im=basis[1], F_re=f[0], F_im=f[1],
                intensity=intensity, relative=ratio, category=category(lattice, basis),
                direct_re_over_S=numerical.real, direct_im_over_S=numerical.imag,
                direct_relative=binary_ratio, threshold=threshold,
                exact_threshold_zero=int(ratio <= threshold),
                float_threshold_zero=int(binary_ratio <= threshold))


def inspect(cell, g, threshold):
    row = record(cell, g, threshold)
    print(f"{cell.lattice}   hkl={g}   S={cell.scale}   threshold={threshold}")
    for name, sites in (("centering", [(r, 1) for r in TRANSLATIONS[cell.lattice]]),
                        ("basis", cell.sites)):
        print(f"\n{name:10} xyz (cell units)      weight     phase     term (Re,Im)")
        for j, (r, w, p, re, im) in enumerate(terms(g, sites), 1):
            coords = ",".join(str(Q(n, 4)) for n in r)
            print(f"{j:>2}         {coords:20} {str(w):10} {NAMES[p]:9} ({re},{im})")
    for key, value in list(row.items())[3:]:
        print(f"{key:23} {value}")
    # Only this verified reference setting is covered by the space-group certificate.
    if (cell.lattice == "F" and len(cell.sites) == 2
            and {p for p, _ in cell.sites} == {(0, 0, 0), (1, 1, 1)}
            and cell.sites[0][1] == cell.sites[1][1]):
        from diamond_symmetry import show
        show(g)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Explain exact conventional-cell reflection amplitudes.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("inspect", "scan"):
        sub = commands.add_parser(name)
        sub.add_argument("cell", type=Path, help="JSON cell with P/I/F and a basis array")
        sub.add_argument("--weight", action="append", default=[], metavar="INDEX=VALUE",
                         help="override a 1-based basis weight, e.g. 2=1001/1000")
        sub.add_argument("--threshold", default="1/1000000", help="relative intensity cutoff, inclusive")
        if name == "inspect":
            sub.add_argument("hkl", nargs=3, type=int)
        else:
            sub.add_argument("--limit", type=int, default=5, help="maximum absolute index on each axis")
    args = parser.parse_args(argv)
    try:
        cell = Cell.from_json(json.loads(args.cell.read_text(encoding="utf-8")), args.weight)
        threshold = rational(args.threshold)
        if not 0 <= threshold <= 1:
            raise ValueError("threshold must be in [0,1]")
        if args.command == "inspect":
            inspect(cell, args.hkl, threshold)
        else:
            if args.limit < 1:
                raise ValueError("limit must be positive")
            writer = None
            for g in reflections(args.limit):
                row = record(cell, g, threshold)
                if writer is None:
                    writer = csv.DictWriter(sys.stdout, fieldnames=row, lineterminator="\n")
                    writer.writeheader()
                writer.writerow(row)
    except (OSError, ValueError, ZeroDivisionError) as exc:
        parser.exit(2, f"Input error: {exc}\n")


if __name__ == "__main__":
    main()
