"""Regression checks for the independent review, including real CLI outputs."""
import copy
import csv
import json
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from check import invoke, SCORE
from motion import Motion, rightward


def main():
    score=copy.deepcopy(SCORE)
    m=score["movements"][0]
    m.update(frequency_hz=[.5,.5],amplitude=[1,1],phase_deg=[0,0],
             mode_angle_deg=45,decay_per_s=0)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        source=root/"input.json"
        def render(folder):
            source.write_text(json.dumps(score))
            return invoke("--score",source,"--out",root/folder)
        result=render("axis")
        assert result.returncode==0,result.stderr
        art=ET.parse(root/"axis/plate-01.svg").getroot()
        assert "0 rightward passages" in list(art.itertext())
        # The register's six-mm event strokes run from y=331 to 337.
        lines=art.findall("{*}polyline")
        assert not any(line.get("points","").split()[0].endswith(",331") and
                       line.get("points","").split()[-1].endswith(",337") for line in lines)
        with (root/"axis/crossings.csv").open() as f:
            assert not any(row["plate"]=="1" for row in csv.DictReader(f))
        print("45-degree cancellation: plate count 0, score ticks 0, CSV rows 0.")
        score["phase_proofs_deg"]=[-360,0,360]
        result=render("dup")
        assert result.returncode!=0 and "modulo 360" in result.stderr and not (root/"dup").exists()
        score["phase_proofs_deg"]=[-180,0,180]
        assert render("half").returncode!=0
        score["phase_proofs_deg"]=SCORE["phase_proofs_deg"]
        m["duration_s"]=6
        assert render("short").returncode==0
        page=ET.parse(root/"short/plate-04.svg").getroot()
        assert "6-second" in page.find("{*}desc").text
        assert "Window  0-6 s" in list(page.itertext())
        print("Congruent proofs rejected at 360 and 180 degrees. Six-second SVG text and description agree.")
    def transit(values):
        return rightward(list(zip(values,range(len(values)))),1,1e-13,0)
    assert transit([-1,0,1])==[(1,1)]
    assert transit([-1,0,1e-15,-1e-15,0,1])==[(2.5,2.5)]
    for values in ([-1,0,-1],[0,1],[0,0,0],[-1,0,0],[1,0,-1]):
        assert transit(values)==[]
    # A real small-amplitude horizontal component survives the numerical gate.
    m.update(mode_angle_deg=45+1e-7,duration_s=54)
    motion=Motion(m)
    small=motion.passages(motion.sample(54,96),96)
    assert len(small)==27 and max(abs(t-(.5+2*i)) for i,(t,y) in enumerate(small))<1e-6
    # sin(pi*t) is rising at both 0 and 6 seconds: count 2,4,6 exactly once each.
    m.update(mode_angle_deg=0,phase_deg=[-90,0],duration_s=6)
    motion=Motion(m)
    end=motion.passages(motion.sample(6,96),96)
    assert [t for t,y in end]==[2,4,6]
    print("Touches, gate dwell, endpoint roots, and 27 sub-microunit crossings passed.")


if __name__=="__main__":
    main()
