"""Inject a known declaration error into the RP-1810 #02 geometry sample."""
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
    root.write(output, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fault", choices=("missing","wrong","both"), default="both")
    args = parser.parse_args()
    variant(args.source, args.output, args.fault)
