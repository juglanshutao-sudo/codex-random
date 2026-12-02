"""Compare next text at each computed CFI against its marker in the companion edition."""
import hashlib
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from crosswalk import load

SEM = "{http://www.idpf.org/2007/ops}type"
files = list(map(Path, sys.argv[1:]))
hashes = [hashlib.sha256(p.read_bytes()).hexdigest() for p in files]
assert hashes == [
    "85d17e1ee1d39d3e9f59ee959e92a808456c5c371036cba560634c01292c5e06",
    "1247a5dbd2f123b62f4185ad74bfcda69123540ca1145c74ba77158d0847130a",
]


def document(path):
    with ZipFile(path) as epub:
        return ET.fromstring(epub.read("EPUB/georgia.xhtml"))


def chunks(node):
    yield (node, "text", node.text or "")
    for child in node:
        yield from chunks(child)
        yield (child, "tail", child.tail or "")


def following(events, element, where, units):
    i = next(i for i, (node, kind, _) in enumerate(events) if node is element and kind == where)
    first = events[i][2].encode("utf-16-le")[units*2:].decode("utf-16-le")
    return " ".join((first + "".join(e[2] for e in events[i+1:])).split())[:40]


index = load(str(files[0]))
cfi, marked = map(document, files)
unmarked_events, marked_events = list(chunks(cfi)), list(chunks(marked))
elements = list(cfi.iter())
checks = []
for marker in marked.iter():
    if marker.get(SEM) != "pagebreak":
        continue
    label = "".join(marker.itertext()).strip()
    match, = index.lookup(label)["pages"]
    elem, slot = elements[match["position"]], match["text_slot"]
    actual = following(unmarked_events, elem if slot == 0 else elem[slot-1],
                       "text" if slot == 0 else "tail", match["utf16_offset"])
    expected = following(marked_events, marker, "tail", 0)
    assert actual == expected, (label, actual, expected)
    reverse = index.locate(match["reference"])
    assert reverse["state"] == "found" and reverse["basis"] == "exact"
    assert reverse["pages"][0]["label"] == label
    checks.append({"label": label, "same_following_40_characters": True,
                   "reverse_exact": True, "utf16_offset": match["utf16_offset"]})
assert [c["label"] for c in checks] == [str(n) for n in range(752, 759)]
print(json.dumps({"checked_editions_sha256": hashes, "paired_boundaries": checks}, indent=2))
