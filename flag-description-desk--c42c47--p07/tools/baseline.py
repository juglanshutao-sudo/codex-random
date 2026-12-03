"""Independent XML walk used for the V0 gold reference."""
from pathlib import Path
import sys, json
import xml.etree.ElementTree as ET
import hashlib
data = Path(sys.argv[1]).read_bytes()
root = ET.fromstring(data)
controls = {x.get("id"): x for x in root.findall("control")}
links = {x.get("id"): x for x in root.findall("course-control")}
routes = {}
for route in root.findall("course"):
    ref = route.find("first").get("course-control")
    sequence = []
    seen = set()
    while ref:
        assert ref not in seen
        seen.add(ref)
        visit = links[ref]
        control = controls[visit.get("control")]
        sequence.append(control.findtext("code") or control.get("kind"))
        following = visit.find("next")
        ref = following.get("course-control") if following is not None else None
    routes[route.findtext("name")] = sequence
cp = next(c for c in controls.values() if c.findtext("code") == "31")
boxes = {d.get("box"):d.get("iof-2004-ref") for d in cp.findall("description")}
assert boxes == {"D":"2.6","G":"11.1NW"}
print(json.dumps(dict(sha256=hashlib.sha256(data).hexdigest(),standard=root.find("event/standards").get("description"),point31=boxes,routes=routes),indent=2))
