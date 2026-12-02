"""Measure physical pen travel by reading Rose Lathe's exported M ... Z paths."""
import argparse
import json
from pathlib import Path
from xml.etree import ElementTree as ET


def read_loops(path):
    root = ET.parse(path).getroot()
    width, height = (float(root.attrib[key].removesuffix('mm')) for key in ('width', 'height'))
    if [float(x) for x in root.attrib['viewBox'].split()] != [0, 0, width, height]:
        raise ValueError("expected a Rose Lathe SVG whose units are millimetres")
    groups = []
    for group in root.findall('{*}g'):
        loops = []
        for node in group.findall('{*}path'):
            parts = node.attrib['d'].split()
            if parts[0] != 'M' or parts[-1] != 'Z':
                raise ValueError("expected a closed polyline")
            loops.append([complex(*map(float, p.split(','))) for p in parts[1:-1]])
        groups.append(loops)
    if not groups or not all(groups):
        raise ValueError("no engraved groups")
    return groups


def measure(groups):
    ink = travel = 0
    for loops in groups:
        previous = None
        for loop in loops:
            ink += sum(abs(v - loop[i-1]) for i, v in enumerate(loop))
            if previous is not None:
                travel += abs(previous - loop[0])
            previous = loop[0]
    return {"drawn_mm": round(ink, 4), "same_group_lifts_mm": round(travel, 4)}


def canonical(loop):
    # Our sampled radial paths may revisit one vertex after an integer turn.
    low = min((p.real, p.imag) for p in loop)
    pairs = [(p.real, p.imag) for p in loop]
    return min(pairs[i:] + pairs[:i] for i, p in enumerate(pairs) if p == low)


def compare(before, after):
    a, b = read_loops(before), read_loops(after)
    if [[canonical(loop) for loop in g] for g in a] != [[canonical(loop) for loop in g] for g in b]:
        raise ValueError("drawing paths differ beyond cyclic vertex rotation")
    return {"baseline": measure(a), "edition": measure(b), "all_cyclic_paths_equal": True}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('edition', type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.baseline, args.edition), indent=2))
