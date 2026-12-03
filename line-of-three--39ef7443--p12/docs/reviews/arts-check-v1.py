"""Run from project directory, passing the reviewer's offset JSON as the sole argument."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as E
from PIL import Image

ns = "{http://www.w3.org/2000/svg}"


def cmd(*args, expected=0):
    result = subprocess.run(list(map(str,args)),capture_output=True,text=True)
    assert result.returncode == expected,(args,result.stderr)
    return result.stdout if expected == 0 else result.stderr.strip()


def read(plate,a,b):
    return json.loads(cmd("python","press.py","read",plate,a,b))


with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    for name,a,b,expected in (("ink",4,5,20),("focus",48,24,16),("trim",14,6,22)):
        folder=tmp/name
        cmd("python","press.py","build",f"examples/{name}.json",folder)
        r=read(folder/"plate.svg",a,b)
        assert abs(r["read"]-expected)<1e-6
        cmd("python","render.py",folder)
        info = cmd("pdfinfo",folder/"edition.pdf")
        s=re.search(r"Pages:\s+(\d+).*?Page size:\s+([\d.]+) x ([\d.]+) pts",info,re.S)
        assert s[1]=="2"
        print(name,"contacts",a,b,"read",r["read"],"PDF pages",s[1],
              "dimensions mm",*[round(float(k)*25.4/72,3) for k in (s[2],s[3])])
    ink=tmp/"ink"/"plate.svg"
    r=read(ink,24,12)
    assert r["status"]=="outside" and r["read"] is None
    print("24 x 12",r["status"],r["read"])
    print("off input",cmd("python","press.py","read",ink,25,12,expected=2))
    im=Image.open(tmp/'ink'/'preview-1.png').convert('RGB')
    def row(x,lo,hi):
        rows=[y for y in range(lo,hi) if max(im.getpixel((x,y)))<170]
        return sum(rows)/len(rows)
    # Windows visually identified at the printed 4, 5 and 20 numerals in the
    # 100 dpi rendering of the PDF. Sample ink along the major horizontal ticks.
    ya,yb,yc=row(104,646,659),row(723,601,614),row(334,630,643)
    ycross=ya+(yb-ya)*(328-110)/(716-110)
    assert abs(ycross-yc)<1
    print("PDF raster A4, B5, C20 y px",ya,yb,yc,"cross y",round(ycross,3))
    def altered(name,change):
        tree=E.parse(ink)
        change(tree)
        path=tmp/(name+'.svg')
        tree.write(path)
        return path
    def no_hidden_value(tree):
        for node in tree.iter():
            node.attrib.pop('data-value',None)
    without=altered('no-values',no_hidden_value)
    print("no data-value",read(without,4,5)["read"])
    def hidden(tree):
        tree.find(f".//{ns}g[@id='ruler-C']").set("display","none")
    invisible=altered('invisible-centre',hidden)
    print("invisible C",read(invisible,4,5)["read"])
    def duplicate(tree):
        labels=tree.find(f".//{ns}g[@id='ruler-C']").findall(ns+"text")
        labels[1].text=labels[0].text
    repeated=altered('repeated',duplicate)
    print("non-monotone labels",cmd("python","press.py","read",repeated,4,5,expected=2))
    offset=tmp/'offset'
    report=json.loads(cmd("python","press.py","build",sys.argv[1],offset))
    card=E.parse(offset/'practice.svg')
    txt=[n.text for n in card.iter(ns+'text')]
    print("offset report", [(o["a"],o["b"],o["read"]) for o in report["checks"]])
    print("offset trial card and key",txt[txt.index('01'):txt.index('Answer key')+3])
