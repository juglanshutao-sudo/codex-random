"""Replay the two alignment hazards using only the Python standard library."""
import itertools
import json
from pathlib import Path
import xml.etree.ElementTree as ET

source = Path(__file__).resolve().parents[1] / "fixtures/rest-stop.kml"
ns = {"k": "http://www.opengis.net/kml/2.2", "g": "http://www.google.com/kml/ext/2.2"}
tracks = ET.parse(source).findall(".//g:Track", ns)
times = [n.text for n in tracks[0].findall("k:when", ns)]
coords = [n.text for n in tracks[0].findall("g:coord", ns)]
unsafe = list(zip(times, filter(None, coords)))
indexed = [(w, c) for w, c in zip(times, coords, strict=True) if c]
t3 = [n.text for n in tracks[2].findall("k:when", ns)]
c3 = [n.text for n in tracks[2].findall("g:coord", ns)]
assignments = [list(zip(indices, c3)) for indices in itertools.combinations(range(1, len(t3)+1), len(c3))]
print(json.dumps({"compacted_pairs": unsafe, "position_pairs": indexed,
                  "possible_order_preserving_mappings_if_one_tag_was_deleted": assignments},
                 indent=2))
assert unsafe[-1][0] == times[1] and indexed[-1][0] == times[2] and len(assignments) == 3
