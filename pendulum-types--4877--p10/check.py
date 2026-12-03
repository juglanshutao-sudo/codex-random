"""Rerunnable numerical, print-container and entry-point checks (stdlib only)."""
import copy
import csv
import hashlib
import json
import math
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from motion import Motion
from probe import measure, xy

ROOT=Path(__file__).resolve().parent
SCORE=json.loads((ROOT/"score.json").read_text())


def invoke(*args):
    return subprocess.run([sys.executable,"-B",str(ROOT/"edition.py"),*map(str,args)],capture_output=True,text=True)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    for m in SCORE["movements"]:
        # Separate central difference check against the damped matrix equation.
        f,g = m["frequency_hz"]
        d = m["decay_per_s"]
        a,b = (math.tau*f)**2+d*d,(math.tau*g)**2+d*d
        c,s = math.cos(math.radians(m["mode_angle_deg"])),math.sin(math.radians(m["mode_angle_deg"]))
        kxx,kxy,kyy = a*c*c+b*s*s,(a-b)*s*c,a*s*s+b*c*c
        worst=0.
        h=1e-4
        motion=Motion(m)
        for t in (.2,3.49,15.32,30.75):
            before,now,after=[motion.point(t+u) for u in (-h,0,h)]
            assert math.dist(now,xy(m,t))<1e-13
            stiffness=(kxx*now[0]+kxy*now[1],kxy*now[0]+kyy*now[1])
            for i in range(2):
                residual=(after[i]+before[i]-2*now[i])/h**2+d*(after[i]-before[i])/h+stiffness[i]
                worst=max(worst,abs(residual))
        err,cross=measure(m,96)
        _,fine=measure(m,192)
        drift=max(abs(x-y) for x,y in zip(cross,fine))
        assert worst<8e-6 and err<.05 and len(cross)==len(fine) and drift<.001
        print(f"{m['name']:5s} ODE residual {worst:.7g}; chord {err:.5f} mm; {len(cross)} passages; timing {drift:.8f} s")
    with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp)
        for angle,folder in [(0,"first"),(0,"again"),(30,"phase")]:
            result=invoke("--phase",angle,"--out",out/folder)
            assert result.returncode==0,result.stderr
        for file in sorted((out/"first").iterdir()):
            assert digest(file)==digest(out/"again"/file.name)==digest(ROOT/"plates"/file.name)
            assert digest(file)!=digest(out/"phase"/file.name)
        for name in (out/"first").glob("*.svg"):
            tree=ET.parse(name)
            assert tree.getroot().get("width")=="297mm"
        pdf=(out/"first"/"pendulum-types.pdf").read_bytes()
        xref=int(re.search(rb'startxref\n(\d+)',pdf)[1])
        assert pdf[xref:xref+4]==b"xref" and pdf.count(b"/Type /Page ")==4
        with (out/"first"/"crossings.csv").open() as f:
            rows=list(csv.DictReader(f))
        assert len(rows)==73
        for m in SCORE["movements"]:
            events=[float(r["time_s"]) for r in rows if r["movement"]==m["name"]]
            assert events==sorted(events)
            assert all(abs(xy(m,t)[0])<.0004 for t in events)
        with (out/"first"/"registration.csv").open() as f:
            proofs=list(csv.DictReader(f))
        assert len(proofs)==9
        for r in proofs:
            m=SCORE["movements"][int(r["plate"])-1]
            delta=math.radians(float(r["relative_phase_deg"]))
            hz=SCORE["sample_hz"]
            duration=int(r["window_s"])
            scale=float(r["mm_per_world"])
            def reference_gap(i):
                t=i/hz
                b=math.tau*m["frequency_hz"][1]*t+math.radians(m["phase_deg"][1])
                return scale*m["amplitude"][1]*math.exp(-m["decay_per_s"]*t)*abs(math.cos(b+delta)-math.cos(b))
            idx=max(range(duration*hz+1),key=reference_gap)
            assert abs(reference_gap(idx)-float(r["peak_gap_mm"]))<1e-7
            assert abs(idx/hz-float(r["time_s"]))<1e-8
            p=(float(r["ref_x"]),float(r["ref_y"]))
            q=(float(r["shifted_x"]),float(r["shifted_y"]))
            assert abs(math.dist(p,q)*scale-reference_gap(idx))<1e-7
        print("9 registration cells match separately evaluated modal gaps, timestamps and world coordinates.")
        assert invoke("--phase","nan","--out",out/"bad").returncode!=0
        bad=copy.deepcopy(SCORE)
        bad["movements"][0]["frequency_hz"]=[999,1]
        input_path=out/"invalid.json"
        input_path.write_text(json.dumps(bad))
        assert invoke("--score",input_path,"--out",out/"bad").returncode!=0
        assert not (out/"bad").exists()
        # Exactly independent paper axes and exactly zero detuning are both allowed.
        independent=copy.deepcopy(SCORE)
        independent["movements"][0].update(mode_angle_deg=0,frequency_hz=[.5,.5],decay_per_s=0)
        input_path.write_text(json.dumps(independent))
        result=invoke("--score",input_path,"--out",out/"independent")
        assert result.returncode==0,result.stderr
        periodic = copy.deepcopy(SCORE)
        periodic["movements"][0].update(mode_angle_deg=0, frequency_hz=[1, 1], amplitude=[1, 1],
                                        phase_deg=[0, 0], decay_per_s=0)
        periodic["phase_proofs_deg"] = [-90, 0, 90]
        input_path.write_text(json.dumps(periodic))
        result = invoke("--score",input_path,"--out",out/"periodic")
        assert result.returncode == 0, result.stderr
        with (out/"periodic"/"registration.csv").open() as source:
            times = [float(row["time_s"]) for row in csv.DictReader(source) if row["plate"] == "1"]
        assert times == [.375, 0, .125], times
        print("Repeated equal maxima: earliest samples at −90°, 0°, +90°:", times)
        print("4 PDF pages, 4 parsed SVGs, 73 CSV events; exact repeat; changed phase; independent and invalid input passed.")


if __name__=="__main__":
    main()
    subprocess.run([sys.executable,"-B",str(ROOT/"review_check.py")],check=True)
