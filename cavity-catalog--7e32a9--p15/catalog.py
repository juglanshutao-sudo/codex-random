"""Zero- and one-dimensional persistence of closed grayscale pixel squares."""
import argparse
import json
from collections import deque
from pathlib import Path
from array import array

MAX_PIXELS = 1_000_000
FOUR = ((-1, 0), (1, 0), (0, -1), (0, 1))
EIGHT = FOUR + ((-1, -1), (1, -1), (-1, 1), (1, 1))


def image_shape(image):
    height = len(image)
    width = len(image[0]) if height else 0
    if not width or width * height > MAX_PIXELS or any(len(row) != width for row in image):
        raise ValueError(f"expected a rectangular image of 1 to {MAX_PIXELS} pixels")
    if any(type(value) is not int or not 0 <= value <= 65535 for row in image for value in row):
        raise ValueError("pixel values must be integers between 0 and 65535")
    return width, height


def neighbors(index, width, height, adjacency):
    y, x = divmod(index, width)
    for dx, dy in adjacency:
        nx, ny = x + dx, y + dy
        if 0 <= nx < width and 0 <= ny < height:
            yield ny * width + nx


def xy(index, width):
    return [index % width, index // width]


class Components:
    def __init__(self, count):
        self.parent = array("i", [-1]) * count
        self.size = array("i", [0]) * count
        self.elder = array("i", [-1]) * count
        self.rank = array("i", [-1]) * count

    def add(self, index, rank):
        self.parent[index] = self.elder[index] = index
        self.size[index] = 1
        self.rank[index] = rank

    def root(self, index):
        while index != self.parent[index]:
            self.parent[index] = self.parent[self.parent[index]]
            index = self.parent[index]
        return index

    def merge(self, first, second):
        left, right = self.root(first), self.root(second)
        if left == right:
            return None
        older = self.elder[left]
        younger = self.elder[right]
        if self.rank[younger] < self.rank[older]:
            older, younger = younger, older
        if self.size[left] < self.size[right]:
            left, right = right, left
        self.parent[right] = left
        self.size[left] += self.size[right]
        self.elder[left] = older
        return younger


def sweep(values, width, height, *, reverse=False):
    # Stable sorting breaks ties by raster index. Equal-level merges are hidden.
    order = sorted(range(len(values)), key=values.__getitem__, reverse=reverse)
    exterior = len(values)
    groups = Components(exterior + reverse)
    if reverse:
        groups.add(exterior, -1)
    bars = []
    for rank, pixel in enumerate(order):
        groups.add(pixel, rank)
        adjacent = list(neighbors(pixel, width, height, FOUR if reverse else EIGHT))
        x, y = xy(pixel, width)
        if reverse and (x in (0, width - 1) or y in (0, height - 1)):
            adjacent.append(exterior)
        for neighbor in adjacent:
            if groups.parent[neighbor] < 0:
                continue
            lost = groups.merge(pixel, neighbor)
            if lost is None or values[lost] == values[pixel]:
                continue
            born, died = (pixel, lost) if reverse else (lost, pixel)
            bars.append({"birth": values[born], "death": values[died],
                         "birth_pixel": xy(born, width), "death_pixel": xy(died, width)})
    if not reverse:
        first = order[0]
        bars.append({"birth": values[first], "death": None,
                     "birth_pixel": xy(first, width), "death_pixel": None})
    return sorted(bars, key=lambda bar: (bar["birth"], bar["death"] is not None,
                                        bar["death"], bar["birth_pixel"]))


def catalog(image):
    width, height = image_shape(image)
    values = [value for row in image for value in row]
    return [sweep(values, width, height), sweep(values, width, height, reverse=True)]


def section(image, threshold, *, bars=None):
    width, height = image_shape(image)
    remaining = set(range(width * height))
    live_witnesses = {}
    if bars is not None:
        for dimension, intervals in enumerate(bars):
            for number, bar in enumerate(intervals):
                if bar["birth"] <= threshold and (bar["death"] is None or threshold < bar["death"]):
                    x, y = bar["birth_pixel" if dimension == 0 else "death_pixel"]
                    live_witnesses[y * width + x] = number
    components, holes = [], []
    for start in range(width * height):
        if start not in remaining:
            continue
        x, y = xy(start, width)
        foreground = image[y][x] <= threshold
        xmin, ymin, xmax, ymax = x, y, x, y
        queue = deque([start])
        remaining.remove(start)
        size = 0
        bar_index = None
        while queue:
            current = queue.popleft()
            x, y = xy(current, width)
            size += 1
            if current in live_witnesses:
                if bar_index is not None:
                    raise ValueError("multiple live bar witnesses in one threshold region")
                bar_index = live_witnesses[current]
            xmin, ymin = min(xmin, x), min(ymin, y)
            xmax, ymax = max(xmax, x), max(ymax, y)
            for point in neighbors(current, width, height, EIGHT if foreground else FOUR):
                px, py = xy(point, width)
                if point in remaining and (image[py][px] <= threshold) == foreground:
                    remaining.remove(point)
                    queue.append(point)
        region = {"size": size, "witness": xy(start, width), "bounds": [xmin, ymin, xmax, ymax]}
        bounded = xmin > 0 and ymin > 0 and xmax < width - 1 and ymax < height - 1
        if foreground or bounded:
            if bars is not None:
                if bar_index is None:
                    raise ValueError("threshold region lacks a live bar witness")
                region["bar"] = bar_index
            (components if foreground else holes).append(region)
    return {"threshold": threshold, "components": components, "holes": holes}


def load_pgm(path):
    if path.stat().st_size > 16_000_000:
        raise ValueError("PGM file exceeds 16 MB")
    tokens = (word for line in path.read_text(encoding="ascii").splitlines()
              for word in line.partition("#")[0].split())
    if next(tokens, None) != "P2":
        raise ValueError("expected ASCII PGM (P2)")
    try:
        width, height, maximum = (int(next(tokens)) for _ in range(3))
        if min(width, height) < 1 or width * height > MAX_PIXELS or not 1 <= maximum <= 65535:
            raise ValueError("PGM dimensions or maximum out of range")
        image = []
        for _ in range(height):
            row = [int(next(tokens)) for _ in range(width)]
            if any(not 0 <= value <= maximum for value in row):
                raise ValueError("PGM samples exceed the declared range")
            image.append(row)
    except StopIteration as error:
        raise ValueError("PGM ended before all samples were read") from error
    if next(tokens, None) is not None:
        raise ValueError("PGM contains extra samples")
    return image


def load_image(path):
    if path.suffix.lower() != ".png":
        return load_pgm(path)
    try:
        from PIL import Image
    except ImportError as error:
        raise ValueError("install Pillow to read grayscale PNG") from error
    if path.stat().st_size > 16_000_000:
        raise ValueError("PNG file exceeds 16 MB")
    try:
        with path.open("rb") as stream:
            header = stream.read(26)
            if len(header) != 26 or header[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR":
                raise ValueError("expected a PNG signature and IHDR")
            if header[24] not in (8, 16) or header[25] != 0:
                raise ValueError("expected 8- or 16-bit grayscale PNG")
            stream.seek(0)
            with Image.open(stream, formats=["PNG"]) as source:
                width, height = source.size
                if not 1 <= width * height <= MAX_PIXELS:
                    raise ValueError(f"expected an image of 1 to {MAX_PIXELS} pixels")
                if source.mode not in ("L", "I;16"):
                    raise ValueError("expected 8- or 16-bit grayscale PNG")
                if getattr(source, "n_frames", 1) != 1:
                    raise ValueError("expected a single-frame grayscale PNG")
                values = list(source.get_flattened_data())
    except Image.DecompressionBombError as error:
        raise ValueError("PNG dimensions exceed decoder safety limit") from error
    return [values[start:start + width] for start in range(0, len(values), width)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="ASCII PGM (P2) or grayscale PNG")
    parser.add_argument("--threshold", type=int, action="append", default=[],
                        help="report component/hole locations at this threshold (repeatable)")
    args = parser.parse_args()
    try:
        image = load_image(args.image)
        width, height = image_shape(image)
        bars = catalog(image)
        report = {"schema_version": 2, "width": width, "height": height,
                  "bars": {"H0": bars[0], "H1": bars[1]},
                  "sections": [section(image, level, bars=bars) for level in args.threshold]}
    except (OSError, ValueError) as error:
        parser.exit(2, f"catalog: {error}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
