"""Independent narrow feasibility probe. Resolve an Adapt organization by exact XML tags."""
from pathlib import Path
import hashlib
import xml.etree.ElementTree as ET
from zipfile import ZipFile

sample = Path(__file__).resolve().parents[1] / "samples" / "adapt-control.zip"
with ZipFile(sample) as archive:
    xml = archive.read("imsmanifest.xml")
    sha = hashlib.sha1(b"blob " + str(len(xml)).encode() + b"\0" + xml).hexdigest()
    assert sha == "a8f90695c353c0f5a6a2a24a33975055f98190d8"
    root = ET.fromstring(xml)
    org = root.find("{*}organizations/{*}organization")
    item = org.find("{*}item")
    resources = {r.get("identifier"): r for r in root.findall("{*}resources/{*}resource")}
    target = resources[item.get("identifierref")].get("href")
    assert target == "index_lms.html" and archive.read(target)
    print(f"{sha} {org.get('identifier')} / {item.get('identifier')} -> {item.get('identifierref')} -> {target}")
