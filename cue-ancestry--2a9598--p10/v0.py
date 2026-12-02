"""Probe the wrapped-paragraph failure shape from AndroidX Media #3246."""
from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree as ET

root = ET.parse(Path(__file__).parent / "examples/issue-3246.ttml")
ns = {"tt": "http://www.w3.org/ns/ttml"}
paragraphs = root.findall(".//tt:p", ns)
direct = [p for p in paragraphs if "begin" in p.attrib]

def media_time(value):
    hours, minutes, seconds = value.split(":")
    return 3600 * int(hours) + 60 * int(minutes) + Fraction(seconds)

windows = [(p.text, media_time(div.attrib["begin"]), media_time(div.attrib["end"]))
           for div in root.findall(".//tt:div[@begin]", ns) for p in div.findall("tt:p", ns)]
assert not direct and windows == [
    ("Lara.", Fraction(69583, 1000), Fraction(71125, 1000)),
    ("Stil.", Fraction(87208, 1000), Fraction(88833, 1000)),
]
print("paragraph-only extraction:", len(direct), "of", len(paragraphs))
for name, start, end in windows:
    print(name, start, end, "seconds")
