"""Optional independent-import check: install verovio==5.6.0, run from the project."""
from fractions import Fraction
import json
import subprocess
import sys
from xml.etree import ElementTree as ET

import verovio

raw = subprocess.check_output([sys.executable, "-B", "fretwalk.py",
                               "examples/frere-jacques.mel", "--routes", "2", "--format", "json"])
events = json.loads(raw)["routes"][1]["events"]
toolkit = verovio.toolkit()
assert toolkit.loadFile("evidence/frere-jacques.musicxml")
score = ET.fromstring(toolkit.getMEI())
groups = score.findall(".//{*}tabGrp")
assert len(groups) == len(events)
for group, event in zip(groups, events):
    note = group.find("{*}note")
    assert int(note.get("tab.course")) == event["string"]
    assert int(note.get("tab.fret")) == event["fret"]
    assert Fraction(4, int(group.get("dur"))) == Fraction(event["beats"])
print(f"Verovio {toolkit.getVersion()}: {toolkit.getPageCount()} page, "
      f"{len(events)} matching courses, frets and notated durations")
