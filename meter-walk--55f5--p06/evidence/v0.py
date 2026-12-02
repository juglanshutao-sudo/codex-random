"""Hand-traced V0 cursor probe. Run from the project directory."""
import xml.etree.ElementTree as ET
from fractions import Fraction as F

bar = ET.parse("fixtures/desk.musicxml").find("./part/measure[@number='1']")
cursor = F(0)
trace = []
for node in bar:
    length = F(node.findtext("duration", "0")) / 3
    if node.tag == "backup":
        cursor -= length
    elif node.find("chord") is None:
        cursor += length
    trace.append(cursor)
assert trace == [F(4, 3), 4, 4, 1, 1, 2, 4], trace
naive = sum(F(note.findtext("duration", "0")) / 3 for note in bar.findall("note"))
assert naive == 6
print("naive pitched/rest duration sum: 6q; traced end: 4q; voice 2 entry: 1q")
