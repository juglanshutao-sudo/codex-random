"""Run from the frozen project's root. Reads only inputs, writes to a temporary directory."""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

def cli(*args):
    return subprocess.check_output([sys.executable, "-B", *map(str, args)], text=True).strip()

def load(path):
    return json.loads(path.read_text())

from fractions import Fraction
import struct

def narrow(x,fmt):
    return struct.unpack(">"+fmt,struct.pack(">"+fmt,x))[0]

def bits(x,fmt):
    return "0x"+struct.pack(">"+fmt,x).hex()

records=[json.loads(line) for line in cli("make_ieee_fixtures.py").splitlines()]
for row in records:
    x=float(Fraction(row["x"]))
    assert bits(x,"d")==row["source_binary64"]
    assert bits(x,"f")==row["middle_binary32"]
    assert bits(x,"e")==row["direct_binary16"]
    assert bits(narrow(x,"f"),"e")==row["via_binary16"]
print("four IEEE encodings checked:",len(records))
g=50
for cell in (26,411):
    midpoint=Fraction(2049+2*cell,2048)
    nearest_half=(1 if cell%2==0 else -1) * (1<<(g-24))
    for offset in [0,1,-1,nearest_half, nearest_half+(1 if nearest_half>0 else -1)]:
        x=midpoint+Fraction(offset,1<<g)
        s=json.loads(cli("relay.py","locate","--grid-bits",g,"--q",24,"--p",11,"--x",x))
        fx=float(x)
        ulp=int(1024*(narrow(narrow(fx,"f"),"e")-narrow(fx,"e")))
        assert s["query"]["signed_ulp"]==ulp and s["inside_interval"]==bool(ulp)
        print(cell,offset,ulp,s["query"]["ieee_hex"]["direct_binary16"],s["query"]["ieee_hex"]["via_binary16"])
print("V1",cli("reviews/repro-ieee.py").splitlines()[-1])
