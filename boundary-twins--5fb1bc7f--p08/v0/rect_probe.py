"""Independent axis-aligned interval baseline for the one documented air wall."""
import sys
from xml.etree import ElementTree as ET


def rect(node):
    points = [[round(float(c.text), 6) for c in point] for point in node]
    if len(set(p[1] for p in points)) != 1:
        return None
    return (points[0][1], min(p[0] for p in points), max(p[0] for p in points),
            min(p[2] for p in points), max(p[2] for p in points))


def overlap(a, b):
    if a is None or b is None or a[0] != b[0]:
        return 0.0
    return max(0, min(a[2], b[2]) - max(a[1], b[1])) * max(0, min(a[4], b[4]) - max(a[3], b[3]))


root = ET.parse(sys.argv[1]).getroot()
for e in root.iter():
    e.tag = e.tag.rsplit("}", 1)[-1]
surface = rect(root.find(".//Surface[@id='aim0194']/PlanarGeometry/PolyLoop"))
for room in root.findall(".//Building/Space"):
    gross = max(overlap(surface, rect(p)) for p in room.findall("SpaceBoundary/PlanarGeometry/PolyLoop"))
    net = max(overlap(surface, rect(p)) for p in room.findall("ShellGeometry/ClosedShell/PolyLoop"))
    print(f"{room.get('id')} analytical={gross:.6f} ft²  interior-shell={net:.6f} ft²")
    assert abs(gross - 100) < 0.001 and abs(net - 84) < 0.001
edge = (surface[0], surface[2], surface[2] + 1, surface[3], surface[4])
assert overlap(surface, edge) == 0
print("edge-only overlap = 0 ft²")
