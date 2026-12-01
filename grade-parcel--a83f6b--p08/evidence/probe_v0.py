"""Repeat the namespace, mapping and numeric experiment from any directory."""
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cdl import ParcelError, read_collection

SOURCE = (ROOT / "examples/night-train.ccc").read_bytes()
collection = read_collection(SOURCE)
expected = {
    "platform/cool": "0.910 1.03 1.14 -0.018 0.005 0.024 1.04 0.97 1.02 0.83".split(),
    "cabin/warm": "1.125 1.01 0.89 0.012 -0.004 -0.021 0.96 1.01 1.07 1.08".split(),
}
for shot, pick in [("NT_021A", "cabin/warm"), ("NT_034B", "platform/cool"), ("NT_041A", "cabin/warm")]:
    sidecar = ET.fromstring(collection.select(pick).xml)
    ns = "{urn:ASC:CDL:v1.2}"
    assert sidecar.tag == ns + "ColorCorrection" and sidecar.get("id") == pick
    values = []
    for name in ("Slope", "Offset", "Power", "Saturation"):
        values.extend(sidecar.find(".//" + ns + name).text.split())
    assert values == expected[pick]
    if pick == "platform/cool":
        ext = "{urn:gradeparcel:illustrative-metadata}"
        assert sidecar.find(ext + "Note").get(ext + "author") == "DIT"
    print(json.dumps([shot, pick, values]))
for name, action in [
    ("short triplet", lambda: read_collection(SOURCE.replace(b"0.910 1.03 1.14", b"0.910 1.03"))),
    ("foreign power", lambda: read_collection(SOURCE.replace(b"<Power>", b"<lab:Power>").replace(b"</Power>", b"</lab:Power>"))),
    ("unknown assignment", lambda: collection.select("cabin/missing")),
]:
    try:
        action()
    except ParcelError as exc:
        print(name, "=>", str(exc))
    else:
        raise AssertionError(name)
