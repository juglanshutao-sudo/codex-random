"""Recreate published/curves.csv from the deposited Figure 4 raster."""
import csv
from pathlib import Path
from statistics import median
from PIL import Image

ROOT = Path(__file__).resolve().parents[1] / "examples" / "published"

def extract(direction, source):
    # PDF object 94 is 474 × 297 pixels. Coordinates are pixel centers.
    positive = (lambda r, g, b: b - r > 23) if direction == "MD" else (lambda r, g, b: r - b > 45)
    last, upper, corner, floor = (228, 38, (229.5, 42), 230) if direction == "MD" else (381, 138, (382.0, 142.5), 383.5)
    coords = [(52.3, 243.0)]
    for x in range(54, last + 1):
        ys = [y for y in range(upper, 243) if positive(*source.getpixel((x, y)))]
        if ys:
            coords.append((x, median(ys)))
    coords.append(corner)
    # Sample the visible falling stroke by rows. Marker outlines may obscure a row.
    for y in range(round(corner[1]) + 3, 243, 3):
        xs = [x for x in range(int(corner[0])-1, int(floor)+2) if positive(*source.getpixel((x, y)))]
        if xs:
            coords.append((max(coords[-1][0], median(xs)), y))
    coords.append((max(coords[-1][0], floor), 243.0))
    return [(round((x - 52.3) * 5 / (455.0 - 52.3), 6), round((243.0 - y) * 40 / (243.0 - 10.5), 6)) for x,y in coords]

if __name__ == "__main__":
    im = Image.open(ROOT / "figure4.png").convert("RGB")
    with (ROOT / "curves.csv").open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["id", "extension", "load"])
        for d in ["MD","CD"]:
            for strain, stress in extract(d, im):
                writer.writerow(["Fig4-"+d, strain, stress])
