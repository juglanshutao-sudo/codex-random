"""Read a custom printed edition in both directions, then inspect its A4 print geometry."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

def cli(*args):
    return subprocess.run([sys.executable,"-B","quote_weft.py",*map(str,args)],text=True,capture_output=True)

def svg_bounds(path):
    svg=ET.parse(path)
    cells=[]
    for el in svg.iter():
        if el.tag.endswith("rect") and el.get("data-zone")=="answer":
            y=float(el.get("y")); cells.append((y,y+float(el.get("height"))))
    footer=[float(el.get("y1")) for el in svg.iter() if el.tag.endswith("line")][-1]
    return sorted(set(cells)),footer

with tempfile.TemporaryDirectory() as work:
    d=Path(work)
    answers=["COUNTER","WEIGHTS","WEATHER","PROOFING","AFTERTHOUGHTS","OVERTHINKING"]
    clues=["Helpful surface in a small shop.","What a scale compares.","It changes with the wind.",
           "Checking a draft or letting bread rise.","Ideas arriving too late.","Thinking past the point of help."]
    quote="Counterweights, weatherproofing, afterthoughts, overthinking."
    source={"format":"weft-draft/1","title":"Workshop margins","quote":quote,
            "signature":"CWWPAO","bank":dict(zip(answers,clues)),"locks":{"B":"WEIGHTS"}}
    draft=d/"draft.json"
    draft.write_text(json.dumps(source))
    normal=cli("make",draft,d/"first")
    report=json.loads(normal.stdout)
    assert normal.returncode==0
    print("make",report["status"],"count",report["count"],"revision",report["revision"][:12],"quote length",len(quote))
    key=list(csv.DictReader((d/"first/key.csv").open()))
    assert [int(x["quote_number"]) for x in key]==list(range(1,len(key)+1))
    assert "".join(x["letter"] for x in key)=="".join(c.upper() for c in quote if c.isalpha())
    for i,answer in enumerate(answers):
        ordered=sorted((x for x in key if x["slot"]==chr(65+i)),key=lambda x:int(x["answer_position"]))
        assert "".join(x["letter"] for x in ordered)==answer
    changed=cli("make",draft,d/"other","--lock","B=WEATHER")
    print("changed lock",json.loads(changed.stdout)["answers"], json.loads(changed.stdout)["revision"][:12])
    assert cli("export",d/"first/edition.json",d/"reopened").returncode==0
    assert (d/"first/worksheet.svg").read_bytes()==(d/"reopened/worksheet.svg").read_bytes()
    print("bidirectional map",len(key),"letters, reopen identical")
    budget=cli("solve",draft,"--budget","1")
    print("budget",budget.returncode,json.loads(budget.stdout)["status"])
    cells,footer=svg_bounds(d/"first/worksheet.svg")
    print("answer rows",cells,"footer rule y",footer)
    print("footer crosses rows",[(a,b) for a,b in cells if a<=footer<=b])
    if len(sys.argv)>1:
        Path(sys.argv[1]).write_bytes((d/"first/worksheet.svg").read_bytes())
