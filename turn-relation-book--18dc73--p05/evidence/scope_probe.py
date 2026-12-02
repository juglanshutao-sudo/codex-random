"""Reproduce the reviewed bicycle-only conditional bug and its motorcar control."""
import io
import sys
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from turnbook import inspect

for tag in (None, "oneway:bicycle:conditional", "oneway:motorcar:conditional", "oneway:conditional"):
    xml = ET.parse(ROOT / "examples/three-arms.osm").getroot()
    if tag:
        ET.SubElement(xml.find("way[@id='10']"), "tag", k=tag, v="yes @ (Mo-Fr 07:00-09:00)")
    audit = inspect(io.BytesIO(ET.tostring(xml)), 1)
    print(tag, "rows", len(audit["rows"]), "applied", audit["applied_relations"],
          "diagnostics", [d["code"] for d in audit["diagnostics"]])
