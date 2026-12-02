"""Derive the redistributable York Rd junction snapshot from one API map XML."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

root = ET.parse(sys.argv[1]).getroot()
via = sys.argv[3] if len(sys.argv) > 3 else "270186"
ways = [way for way in root.findall("way") if via in [n.get("ref") for n in way.findall("nd")]]
nodes = {n.get("ref") for way in ways for n in way.findall("nd")}
relations = [r for r in root.findall("relation") if any(
    m.get("role") == "via" and m.get("type") == "node" and m.get("ref") == via
    for m in r.findall("member"))]
output = ET.Element("osm", version="0.6", generator="Turn Relation Book project_sample",
                    attribution="https://www.openstreetmap.org/copyright",
                    license="https://opendatacommons.org/licenses/odbl/1-0/")
for obj in [n for n in root.findall("node") if n.get("id") in nodes] + ways + relations:
    for key in ("user", "uid", "changeset"):
        obj.attrib.pop(key, None)
    output.append(obj)
ET.indent(output)
ET.ElementTree(output).write(Path(sys.argv[2]), encoding="utf-8", xml_declaration=True)
