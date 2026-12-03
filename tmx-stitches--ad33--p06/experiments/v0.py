"""Probe local pairing and external identity independently on one real-format TMX."""
import json
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

fixture = Path(__file__).resolve().parents[1] / "examples" / "parcel.tmx"
rows = []
for tu in ET.parse(fixture).findall("./body/tu"):
    for tuv in tu.findall("tuv"):
        seg = tuv.find("seg")
        begin = Counter(node.get("i") for node in seg.findall("bpt"))
        end = Counter(node.get("i") for node in seg.findall("ept"))
        anchors = [node.get("x") for node in seg if node.tag in ("bpt", "ph")]
        lang = tuv.get("{http://www.w3.org/XML/1998/namespace}lang")
        rows.append(dict(unit=tu.get("tuid"), lang=lang, anchors=anchors,
                         open_ids=list((begin - end).elements()),
                         orphan_ends=list((end - begin).elements())))
assert rows[0]["anchors"] != rows[1]["anchors"]
assert Counter(rows[0]["anchors"]) == Counter(rows[1]["anchors"])
assert rows[2]["open_ids"] == ["7"]
assert rows[3]["anchors"] == rows[4]["anchors"] == [None]
print(json.dumps(rows, ensure_ascii=False, indent=2))
