"""Continuous strip projection diagnostic, plus a replay of ImageDev Table 1."""
import math

from core import crossings, estimates
from geometry import Shape, raster, rotation


def directional_limits(shape, angle):
    """Exact offset integration at the estimator's retained directions.

    The integral of intersections along parallel lines equals twice the
    projection width for a convex solid. Each width already has length units.
    """
    if shape.kind == "circle":
        widths = [shape.width] * 4
    else:
        widths = []
        for normal in (0, 90, 45, 135):
            c, s = rotation(normal - (angle % 360))
            u, v = shape.width * c, shape.height * s
            width = abs(u) + abs(v) if shape.kind == "rectangle" else math.hypot(u, v)
            widths.append(width)
    axis = widths[0] + widths[1]
    return {
        "edges": 2 * axis,
        "crofton2": math.pi * axis / 2,
        "crofton4": math.pi * math.fsum(widths) / 4,
    }


def explain(records, shape, angle):
    limits = directional_limits(shape, angle)
    print("Signed contributions (% of truth)")
    print("method        continuous    direction %      grid %     total %")
    for record in records:
        method = record["method"]
        truth = record["truth"]
        continuous = limits[method]
        direction = 100 * ((continuous - truth) / truth)
        grid = 100 * ((record["estimate"] - continuous) / truth)
        print(f"{method:10}  {continuous:12.6g}  {direction:+11.4f}  "
              f"{grid:+10.4f}  {record['relative_pct']:+10.4f}")


def published_disks():
    # Printed Crofton estimates in ImageDev 2025-1, Geometry / Table 1.
    print("ImageDev Table 1 | pitch 1, phase (0,0), closed disk, center inclusion")
    print("diameter    published      measured    pixels       H,V,D+,D-")
    for diameter, published in ((3, 8.04), (11, 33.94), (31, 96.46), (55, 171.92)):
        disk = Shape("circle", diameter, diameter)
        rows, _ = raster(disk, 1, 0, 0, 0)
        counts = crossings(rows)
        measured = estimates(counts, 1)["crofton4"]
        pixels = sum(row.bit_count() for row in rows)
        print(f"{diameter:8}  {published:11.2f}  {measured:12.4f}  {pixels:8}    {counts}")


if __name__ == "__main__":
    published_disks()
