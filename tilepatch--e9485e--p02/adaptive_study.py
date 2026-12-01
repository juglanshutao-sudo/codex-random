"""Measure the optional post-review encoder on counterexamples and a mixed field."""
import argparse
import csv
import io
from pathlib import Path

from experiment import field
from tilepatch import Archive, encode


def trials():
    yield "plane", 32, False, [[1000+x+y for x in range(117)] for y in range(91)]
    yield "checker", 24, True, [[32767 if (x+y)%2 else -32768 for x in range(67)] for y in range(73)]
    mixed = field(37, 0.01)
    for y, row in enumerate(mixed):
        for x in range(len(row)//2):
            row[x] = 1000+x+y
    yield "plane_and_spikes", 32, False, mixed


def run():
    rows = []
    for name, edge, signed, grid in trials():
        width, height = len(grid[0]), len(grid)
        rect = (edge-1, edge-1, min(edge+2, width), min(edge+3, height))
        sizes = []
        for method in ("tilepatch", "zlib", "predzlib", "adaptive"):
            blob = encode(grid, edge, signed, method)
            if Archive(io.BytesIO(blob)).read() != grid:
                raise ValueError(f"{name}/{method}: full decode")
            cold = Archive(io.BytesIO(blob))
            if cold.read(*rect) != [r[rect[0]:rect[2]] for r in grid[rect[1]:rect[3]]]:
                raise ValueError(f"{name}/{method}: window decode")
            if cold.tiles_read != 4:
                raise ValueError(f"{name}/{method}: expected four tile reads")
            sizes.append(len(blob))
            rows.append(dict(grid=name, method=method, bytes=len(blob), cold_tiles=cold.tiles_read,
                             cold_bytes=cold.bytes_read))
        if sizes[-1] > min(sizes[:-1]):
            raise ValueError(f"{name}: adaptive chose larger payloads")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    result = run()
    with args.out.open("w", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=result[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(result)
