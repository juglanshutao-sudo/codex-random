"""Core question: does a reverse declaration identify the same scoped event?"""
from collections import defaultdict
import json
import xml.etree.ElementTree as ET

doc = ET.fromstring("""<object xmlns="http://www.loc.gov/premis/v3">
<linkingEventIdentifier><linkingEventIdentifierType>local</linkingEventIdentifierType>
<linkingEventIdentifierValue>7</linkingEventIdentifierValue></linkingEventIdentifier></object>""")
ns = {"p": "http://www.loc.gov/premis/v3"}
ref = doc.find("p:linkingEventIdentifier", ns)
key = tuple(ref.findtext("p:linkingEventIdentifier" + suffix, namespaces=ns)
            for suffix in ("Type", "Value"))
index = defaultdict(list)
for identity, occurrence in [(("UUID", "7"), "A"), (("local", "7"), "B")]:
    index[identity].append(occurrence)
assert index[key] == ["B"]
index[("local", "7")].append("C")
assert index[key] == ["B", "C"]
print(json.dumps({"key": key, "unique": "B", "after_collision": index[key]}))
