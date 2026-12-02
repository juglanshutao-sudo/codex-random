"""One pre-implementation check: is every sampled restriction node an endpoint?"""
import xml.etree.ElementTree as ET
from pathlib import Path

root = ET.parse(Path(__file__).resolve().parents[1] / "examples/york-stoke.osm")
for relation in root.findall("relation"):
    members = {m.get("role"): m.get("ref") for m in relation.findall("member")}
    for role in ("from", "to"):
        way = root.find(f"way[@id='{members[role]}']")
        refs = [n.get("ref") for n in way.findall("nd")]
        print(relation.get("id"), role, way.get("id"), refs[0], refs[-1],
              "via_is_endpoint", members["via"] in (refs[0], refs[-1]))
