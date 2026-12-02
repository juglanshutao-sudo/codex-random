"""V0: compare a zero-thickness edge with a finite flat contact patch."""
from osgeo import ogr


def hull(points):
    cloud = ogr.Geometry(ogr.wkbMultiPoint)
    for x, y in points:
        pt = ogr.Geometry(ogr.wkbPoint)
        pt.AddPoint_2D(x, y)
        cloud.AddGeometry(pt)
    return cloud.ConvexHull()


for label, offsets in [
    ("line contact", [(-10, 0), (10, 0)]),
    ("flat contact", [(-10, -1), (10, -1), (10, 1), (-10, 1)]),
]:
    for name, ends in [("parallel", [(0, 0), (100, 0)]), ("dot", [(0, 0)])]:
        shape = hull([(x+u, y+v) for x, y in ends for u, v in offsets])
        print(f"{label:13} {name:9} {shape.GetGeometryName():10} area={shape.GetArea():.1f}")
