"""Read a downloaded edition without importing the app; compare its vector cells."""
import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

directory = Path(sys.argv[1])
s = json.loads((directory / "worked-plate.json").read_text())
svg = ET.parse(directory / "worked-plate.svg").getroot()
ns = {"s": "http://www.w3.org/2000/svg"}
assert json.loads(svg.find("s:metadata", ns).text) == s
w, h = s["width"], s["height"]
origin = [int(c, 16) >> b & 1 for c in s["origin"] for b in range(4)]
zero = origin[:]
for t, cell in s["strikes"]:
    if t == 0:
        zero[cell] ^= 1
def transform(bits, offset, table):
    out = [None] * len(bits)
    for y in range(offset, h, 2):
        for x in range(offset, w, 2):
            pos = [((y+dy)%h)*w+(x+dx)%w for dy, dx in ((0,0),(0,1),(1,0),(1,1))]
            encoded = sum(bits[i] << shift for shift, i in enumerate(pos))
            mapped = table[encoded]
            for shift,i in enumerate(pos):
                out[i] = mapped >> shift & 1
    assert None not in out
    return out
def strike(bits, time):
    for t, cell in s["strikes"]:
        if t == time:
            bits[cell] ^= 1
print("edition generation",s["generation"],"strikes",s["strikes"])
bits = zero[:]
for n in range(s["generation"]):
    bits = transform(bits,(n+s["phase"])%2,s["rule"])
    strike(bits,n+1)
vector = [0] * (w*h)
nsfield = svg.find("s:svg[@data-field]", ns)
commands = re.compile(r"M(\d+) (\d+)h(\d+)v1h-(\d+)z")
for run in nsfield.findall("s:path",ns):
    d = run.attrib["d"]
    assert commands.sub("", d) == ""
    for x,y,dx,back in commands.findall(d):
        x,y,dx,back = map(int,(x,y,dx,back))
        assert dx == back and x+dx<=w and y<h
        for i in range(y*w+x,y*w+x+dx):
            assert vector[i] == 0
            vector[i] = 1
assert vector == bits
inverse = [s["rule"].index(i) for i in range(16)]
for n in range(s["generation"],0,-1):
    strike(bits,n)
    bits=transform(bits,(n-1+s["phase"])%2,inverse)
assert bits==zero
print(f"exact match to all {w*h} exported cells; {sum(vector)} inked; reverse matches generation zero")
