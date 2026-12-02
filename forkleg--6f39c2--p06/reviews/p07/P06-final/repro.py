"""Run from a pinned ForkLeg project; only uses stdin/stdout."""
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET
N = "{http://www.orienteering.org/datastandard/3.0}"
raw = Path("examples/pine-loop.xml").read_bytes()
def cli(data, fmt="json"):
    proc = subprocess.run([sys.executable, "-B", "forkleg.py", "-", "-f", fmt],
                          input=data, capture_output=True)
    return proc.returncode, proc.stdout.decode(), proc.stderr.decode().strip()
for case in ("original","invalid-class","invalid-race","no-race-result"):
    dom = ET.fromstring(raw)
    group = dom.find(N+"ClassResult")
    klass = group.find(N+"Class")
    if case=="invalid-class":
        ET.SubElement(klass,N+"Status").text="Invalidated"
    elif case=="invalid-race":
        race=ET.SubElement(klass,N+"RaceClass",{"raceNumber":"1"})
        ET.SubElement(race,N+"Status").text="Invalidated"
    elif case=="no-race-result":
        p=ET.SubElement(group,N+"PersonResult")
        name=ET.SubElement(ET.SubElement(p,N+"Person"),N+"Name")
        ET.SubElement(name,N+"Family").text="Pending"
        ET.SubElement(name,N+"Given").text="Kim"
    data=ET.tostring(dom,encoding="utf-8")
    code,out,err=cli(data)
    rows=json.loads(out) if out else []
    row=next((i for i in rows if i["bib"]=="101" and i["leg"]==4),{})
    print(case, hashlib.sha256(data).hexdigest(), "rc",code,"rows",len(rows),
          {k:row.get(k) for k in ("rank","elapsed_s","n","reason")},err)
a=cli(raw,"csv")[1]
print("byte-identical CSV",a.encode()==Path("examples/debrief.csv").read_bytes())
print("portable CLIs",len(list(csv.DictReader(io.StringIO(a)))),len(json.loads(cli(raw)[1])))
