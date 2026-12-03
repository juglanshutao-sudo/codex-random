"""Run as python check.py <frozen P05>."""
import csv, json, subprocess, sys, tempfile, xml.etree.ElementTree as ET
from collections import defaultdict
from decimal import Decimal as D
from pathlib import Path
p=Path(sys.argv[1]).resolve()
def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f))
with tempfile.TemporaryDirectory() as temp:
    t=Path(temp)
    for name in ["deer-creek","hand"]:
        src=p/"examples"/name
        out=t/name
        subprocess.run([sys.executable,"-B",p/"section.py",src/"section.json",src/"observations.csv","--out",out],check=True,capture_output=True)
        values=sorted(rows(out/"stations.csv"),key=lambda r:D(r["position"]))
        pieces=defaultdict(list)
        for elem in ET.parse(out/"section.svg").iter("{http://www.w3.org/2000/svg}text"):
            if float(elem.attrib["y"])>800 and elem.attrib["class"].startswith("mono"):
                half=int(float(elem.attrib["x"])>480)
                pieces[(half,elem.attrib["y"])].append(elem.text)
        lines=sorted(pieces.values(),key=lambda row:int(row[0]))
        assert len(lines)==len(values)
        for i,(a,b) in enumerate(zip(lines,values),1):
            assert int(a[0])==i and a[1]==b["station"]
            assert list(map(D,a[2:]))==[D(b[k]) for k in ("position","depth","flow")]
        print(name,len(lines),"SVG key/ID/position/depth/signed-flows all agree with exported stations.")
    src=p/"examples/hand"
    custom=(src/"observations.csv").read_text().replace("B,3,2,","B,3,4,").replace("1.2,,0.8","0.2,,0.8")
    changed=t/"field.csv"
    changed.write_text(custom)
    out=t/"revision"
    argv=[sys.executable,"-B",p/"section.py",src/"section.json",changed,"--baseline",src/"section.json",src/"observations.csv","--out",out]
    subprocess.run(argv,check=True,capture_output=True)
    b=next(r for r in rows(out/"changes.csv") if r["station"]=="B")
    assert tuple(D(b[k]) for k in ["flow_delta","depth_effect","velocity_effect"])==(D(0),D(6),D(-6))
    assert D(str(json.loads((out/"summary.json").read_text())["revision"]["net_delta"]))==0
    print("Custom simultaneous B-depth and one velocity edit cancels exactly: signed contributions +6,-6, row delta 0 and net delta 0.")
    bad=t/"absent"
    changed.write_text(custom.replace("0.2,,0.8","0.2,,"))
    argv[-1]=bad
    failed=subprocess.run(argv,capture_output=True)
    assert failed.returncode==2 and not bad.exists()
    changed.write_text(custom)
    subprocess.run(argv,check=True,capture_output=True)
    print("Invalid corrected point produces no bundle; correcting it permits retry to same destination.")
