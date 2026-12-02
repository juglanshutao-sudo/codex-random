"""Measure published SVG tick positions, stroke widths, and the printed legend."""
from math import dist
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
import json
from verify import cli, points


def report(path):
    svg=ET.parse(path/"01-dial.svg").getroot()
    marks={int(el.get("id")[5:]): el for el in svg if el.get("id","").startswith("tick-")}
    minutes=sorted(marks)
    tips=[points(svg, f"tick-{t}")[-1] for t in minutes]
    gaps=[dist(a,b) for a,b in zip(tips,tips[1:])]
    steps=[]
    for h in range(6,18):
        times=[t for t in minutes if h*60<=t<=(h+1)*60]
        assert times[0]==60*h and times[-1]==60*(h+1)
        pitches={b-a for a,b in zip(times,times[1:])}
        assert len(pitches)==1 and pitches<={15,30,60}
        steps.append(pitches.pop())
    return dict(printed_marks=len(minutes), minimum_mm=round(min(gaps),3),
                under_half_mm=sum(g<.5 for g in gaps), step_minutes=steps)


def main():
    results={}
    with TemporaryDirectory() as tmp:
        for lat,r,style in [(3.5,92,84),(-3.5,92,84),(51.75,81,62),(-33.925,78,66)]:
            target=Path(tmp)/str(lat)
            cli("--latitude",lat,"--radius",r,"--style",style,"--out",target)
            res=report(target)
            print(lat,res,flush=True)
            assert res["minimum_mm"]>=1.0
            doc=ET.parse(target/"01-dial.svg").getroot()
            ys=[el.get("y") for el in doc if el.text=="STEP (min)"]
            assert len(ys)==1
            printed=[int(el.text) for el in doc if el.get("y")==ys[0] and el.text.isdecimal()]
            assert printed==res["step_minutes"]
            assert res["printed_marks"]==49 if abs(lat)>30 else res["printed_marks"]<49
            results[str(lat)]=res
    print(json.dumps(results,indent=2))


if __name__=="__main__":
    main()
