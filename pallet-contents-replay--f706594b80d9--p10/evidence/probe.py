"""V0: inspect the published mixed serialized/class observation, without network I/O."""
import hashlib
import json
import sys
from pathlib import Path

raw = Path(sys.argv[1]).read_bytes()
event, = json.loads(raw)["epcisBody"]["eventList"]
print("sha256", hashlib.sha256(raw).hexdigest())
print("event", event["type"], event["action"], event["eventTime"], event["parentID"])
print("observed", *sorted(event["childEPCs"]))
print("classes", [(q["quantity"], q.get("uom", "EA")) for q in event["childQuantityList"]])
assert event["action"] == "OBSERVE" and len(event["childEPCs"]) == len(event["childQuantityList"]) == 2
print("expected packing-source edges: 0")
