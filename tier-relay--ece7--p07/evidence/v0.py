"""Small feasibility probe: distinguish predecessor order from time inheritance."""
from pathlib import Path
from xml.etree import ElementTree as ET
import json

document = ET.parse(Path(__file__).resolve().parents[1] / "examples/harbor.eaf")
nodes = {n.get("ANNOTATION_ID"): n for n in document.findall("./TIER/ANNOTATION/*")}
slots = {n.get("TIME_SLOT_ID"): int(n.get("TIME_VALUE"))
         for n in document.findall("./TIME_ORDER/TIME_SLOT")}
path = ["g2"]
while nodes[path[-1]].tag == "REF_ANNOTATION":
    target = nodes[path[-1]].attrib["ANNOTATION_REF"]
    assert target not in path
    path.append(target)
root = nodes[path[-1]]
span = [slots[root.attrib[attr]] for attr in ("TIME_SLOT_REF1", "TIME_SLOT_REF2")]
previous = nodes["w2"].get("PREVIOUS_ANNOTATION")
assert path == ["g2", "w2", "u1"] and span == [1250, 3120] and previous == "w1"
print(json.dumps({"path": path, "root_interval_ms": span, "w2_predecessor": previous}))
