"""V0 compare a naïve document-order sum with a measure-local cursor."""
from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree as ET

source = Path(__file__).resolve().parents[1] / "examples/rehearsal.musicxml"
for measure in ET.parse(source).findall("part/measure"):
    divisions = int(measure.findtext("attributes/divisions", str(locals().get("divisions", 1))))
    naive = cursor = extent = Fraction(0)
    for item in measure:
        span = Fraction(int(item.findtext("duration", "0")), divisions)
        if item.tag == "note":
            naive += span
        if item.tag == "backup":
            cursor -= span
        if item.tag == "forward" or (item.tag == "note" and item.find("chord") is None):
            cursor += span
        extent = max(extent, cursor)
    print(f"measure={measure.get('number')} sequential={naive} final_cursor={cursor} extent={extent}")
