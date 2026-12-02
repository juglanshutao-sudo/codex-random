"""Reproduce a short custom take, including silent ranks and an XML-sensitive title."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

from organ import ROOT

with tempfile.TemporaryDirectory() as temporary:
    work=Path(temporary)
    source=work/"one.tsv"
    lines=(ROOT/"score.tsv").read_text().splitlines()
    source.write_text(lines[0]+"\n"+lines[1].replace("Intake","Amber & ash")+"\n")
    target=work/"a take"
    subprocess.run([sys.executable,str(ROOT/"organ.py"),str(target),"--score",str(source),"--title","D & A"],check=True)
    source.unlink()
    subprocess.run([sys.executable,str(ROOT/"atlas.py"),str(target)],check=True)
    xml=ET.parse(target/"atlas.svg").getroot()
    notes=xml.findall(".//*[@class='note']")
    words=[x.text for x in xml.iter() if x.text]
    assert len(notes)==4 and "Amber & ash" in words and "D & A" in words and "rests throughout" in words
    bounds=[]
    for note in notes:
        a,b,x=re.fullmatch(r"M([\d.]+) ([\d.]+) H([\d.]+)",note.attrib["d"]).groups()
        bounds.extend([float(a),float(x)])
    assert min(bounds)>=150 and max(bounds)<=1185
    print(json.dumps(dict(note_paths=len(notes),x_limits=[min(bounds),max(bounds)],silent_ranks=words.count("rests throughout"),
                          regenerated_without_source=True)))
