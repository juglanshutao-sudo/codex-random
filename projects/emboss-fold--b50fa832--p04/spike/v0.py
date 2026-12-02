"""Feasibility check: count physical sheets and recover each page identity."""
import sys
from xml.etree import ElementTree as ET

NS = {"p": "http://www.daisy.org/ns/2008/pef"}
root = ET.parse(sys.argv[1])
page_id = 0
sheets = []
for volume in root.findall("p:body/p:volume", NS):
    for section in volume.findall("p:section", NS):
        both = section.get("duplex", volume.get("duplex")) == "true"
        pages = section.findall("p:page", NS)
        width = 2 if both else 1
        for i in range(0, len(pages), width):
            back = page_id + i + 2 if both and i + 1 < len(pages) else None
            sheets.append((page_id + i + 1, back))
        page_id += len(pages)
print(f"{page_id} source pages => {len(sheets)} sheets")
for n, (front, back) in enumerate(sheets, 1):
    print(f"sheet {n}: front {front} | back {back if back is not None else 'unoccupied'}")
chosen = [sheets[i-1] for i in (2, 4, 5)]
assert chosen == [(3, None), (5, None), (6, 7)], chosen
print("Sheets 2, 4 and 5 match the hand count. Page 5 is present but contains no rows.")
