"""产生案例 02 的邻接错误、重叠或合法分片变体。"""
from copy import deepcopy
import argparse
from pathlib import Path
import xml.etree.ElementTree as ET

NS = "http://www.gbxml.org/schema"
ET.register_namespace("", NS)


def variant(source, output, fault):
    if source.resolve() == output.resolve():
        raise ValueError("变体输出不得覆盖原样例")
    root = ET.parse(source)
    def surface(key):
        return root.find(f".//{{{NS}}}Surface[@id='{key}']")
    if fault in ("both", "wrong"):
        surface("aim0138").find(f"{{{NS}}}AdjacentSpaceId").set("spaceIdRef", "aim0090")
    if fault in ("both", "missing"):
        wall = surface("aim0194")
        wall.remove(wall.findall(f"{{{NS}}}AdjacentSpaceId")[1])
    if fault in ("duplicate", "partial", "seam"):
        left = surface("aim0194")
        right = deepcopy(left)
        right.set("id","aim0194-copy")
        pts = f"{{{NS}}}PlanarGeometry/{{{NS}}}PolyLoop/{{{NS}}}CartesianPoint"
        rings = [face.findall(pts) for face in (left, right)]
        xs = [float(p[0].text) for p in rings[0]]
        x0, x1 = min(xs), max(xs)
        intervals = {"duplicate": ((0,1),(0,1)), "partial": ((0,.75),(.25,1)),
                     "seam": ((0,.5),(.5,1))}
        for ring, (low, high) in zip(rings, intervals[fault]):
            for point in ring:
                t = (float(point[0].text)-x0)/(x1-x0)
                point[0].text = format(x0+(x1-x0)*(low+t*(high-low)), ".12g")
        loop = right.find(f"{{{NS}}}PlanarGeometry/{{{NS}}}PolyLoop")
        loop[:] = reversed(loop[:])
        root.find(f"{{{NS}}}Campus").append(right)
    root.write(output, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fault", choices=("missing","wrong","both","duplicate","partial","seam"), default="both")
    args = parser.parse_args()
    variant(args.source, args.output, args.fault)
