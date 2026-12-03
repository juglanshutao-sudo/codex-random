"""Keep geometric facts and object IDs from the official ASHRAE RP-1810 #02."""
import argparse
import hashlib
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZipFile

MEMBER = "02-040120 room.gbxml"
DIGEST = "2a24a460d0b26efb606ee37f07067f5e63fc0bde38a424f38322a6c0b40dccad"
NS = "http://www.gbxml.org/schema"


def extract(archive, destination):
    with ZipFile(archive) as bundle:
        data = bundle.read(MEMBER)
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("上游文件的 SHA256 不匹配")
    original = ET.fromstring(data)
    for element in original.iter():
        element.tag = element.tag.rsplit("}", 1)[-1]
    root = ET.Element("gbXML", xmlns=NS, lengthUnit=original.attrib["lengthUnit"],
                      version=original.attrib["version"])
    campus = ET.SubElement(root, "Campus", id="campus")
    building = ET.SubElement(campus, "Building", id="building")
    for space in original.findall(".//Building/Space"):
        room = ET.SubElement(building, "Space", id=space.attrib["id"])
        for child in space:
            if child.tag in ("ShellGeometry", "SpaceBoundary"):
                room.append(child)
    for src in original.findall(".//Campus/Surface"):
        face = ET.SubElement(campus, "Surface", id=src.attrib["id"], surfaceType=src.attrib["surfaceType"])
        for child in src:
            if child.tag in ("AdjacentSpaceId", "PlanarGeometry"):
                face.append(child)
    ET.indent(root, space="  ")
    ET.ElementTree(root).write(destination, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    extract(args.archive, args.destination)
