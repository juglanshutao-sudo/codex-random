#!/usr/bin/env python3
"""Run end-to-end from fresh files; includes independent neutral-arc references."""
import copy
import csv
from pathlib import Path
import json
import math
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parent
EX=ROOT/"examples"
def run(*args,ok=True):
    r=subprocess.run([sys.executable,"-B",str(ROOT/"fold.py"),*map(str,args)],capture_output=True,text=True)
    assert (r.returncode==0)==ok,(args,r.stdout,r.stderr)
    return r.stdout+r.stderr

def close(a,b):
    assert math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-8),(a,b)

def ref(legs,specs):
    """Construct straight lengths and neutral arcs from the planted values."""
    arcs=[math.radians(abs(deg))*(r+k) for deg,r,k in specs]
    setbacks=[0]+[(r+1)*math.sin(math.radians(abs(deg)))/(1+math.cos(math.radians(abs(deg)))) for deg,r,k in specs]+[0]
    pos=0;centers=[]
    for i,d in enumerate(legs):
        pos+=d-setbacks[i]-setbacks[i+1]
        if i<len(arcs):
            centers.append(pos+arcs[i]/2)
            pos+=arcs[i]
    return pos,centers

def write(p,val):
    p.write_text(json.dumps(val,ensure_ascii=False),encoding="utf-8")
def read(p):
    return json.loads(p.read_text(encoding="utf-8"))

def main():
    with TemporaryDirectory() as tmp:
        root=Path(tmp);lock=root/"lock.json"
        log=run("lock",EX/"config.json",EX/"coupons.csv",lock)
        assert "隔离 X-01" in log and "剔除" in log and "+0.0400" in log
        assert "0.36000" in run("reopen",lock)
        print("PASS mixed-unit coupon input, included angle, exclusion, quarantine, LOO, snapshot reopen")
        cases=[("single",[50,50],[(90,2,.4)]),("offset",[35,24,36],[(90,2,.4),(-60,1.5,.36)]),("offset-inch",[35,24,36],[(90,2,.4),(-60,1.5,.36)])]
        for case,legs,specs in cases:
            out=root/case
            run("unfold",lock,EX/(case+".json"),out)
            p=read(out/"result.json"); n,centers=ref(legs,specs)
            close(p["length"],n)
            for b,x in zip(p["bends"],centers):
                close(b["x"],x)
            svg=ET.parse(out/"flat.svg").getroot()
            close(float(svg.find(".//{*}rect").attrib["width"]),n)
            for b in p["bends"]:
                line=svg.find(f".//{{*}}line[@id='{b['id']}']")
                close(float(line.attrib["x1"]),b["x"])
            assert (out/"sheet.html").is_file()
            assert len(list(csv.DictReader((out/"bends.csv").open())))==len(centers)
            assert (out/"calibration.lock.json").read_bytes()==lock.read_bytes()
            assert "已存在" in run("unfold",lock,EX/(case+".json"),out,ok=False)
            print(f"PASS {case}: length {n:.8f} mm, centers {[round(x,7) for x in centers]}, physical SVG and CSV")
        # Same-sign U section, repeated use of a single estimated BD.
        u=read(EX/"offset.json");u["bends"]=[u["bends"][0]]*2;path=root/"u.json";write(path,u)
        run("unfold",lock,path,root/"u");out=read(root/"u"/"result.json")
        n,centers=ref([35,24,36],[(90,2,.4)]*2);close(n,out["length"])
        close(out["u_mean"],2*math.sqrt(.02449489742783178**2/4+3*.01**2))
        print("PASS same-sign U, shared calibration uncertainty, strength of correlation")
        bad=root/"bad";assert "L2" in run("unfold",lock,EX/"overlap.json",bad,ok=False)
        assert not bad.exists()
        for key,val in [("tool","other"),("r",1.999),("turn",89.99),("face","flipped")]:
            p=read(EX/"offset.json");p["bends"][0][key]=val;write(path,p)
            assert "B1" in run("unfold",lock,path,bad,ok=False)
        p=read(EX/"offset.json");p["t"]=1.01;write(path,p)
        assert "B1" in run("unfold",lock,path,bad,ok=False)
        print("PASS overlapping bend zones; wrong die, face, radius, thickness and turn all blocked")
        rows=list(csv.DictReader((EX/"coupons.csv").open()))
        for scenario in ("missing","outlier","dup","nan"):
            r=copy.deepcopy(rows)
            if scenario=="missing": r=[x for x in r if x["id"]!="B-02"]
            if scenario=="outlier": r[4]["exclude"]=""
            if scenario=="dup": r[-1]["id"]="A-01"
            if scenario=="nan": r[2]["blank"]="NaN"
            source=root/"input.csv"
            with source.open("w",newline="") as f:
                w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(r)
            rejected=root/"rejected.json"
            assert "无法完成" in run("lock",EX/"config.json",source,rejected,ok=False) and not rejected.exists()
        altered=read(lock);altered["body"]["config"]["source"]="measured";write(root/"altered",altered)
        assert "校验失败" in run("reopen",root/"altered",ok=False)
        assert "已存在" in run("unfold",lock,EX/"offset.json",root/"offset",ok=False)
        print("PASS insufficient samples, unreviewed outlier, duplicate, nonfinite, tamper and overwrite recovery")
        # Rebuild from exported inputs in a clean directory after original files are gone.
        packet=root/"offset";lock.unlink()
        run("unfold",packet/"calibration.lock.json",packet/"plan.json",root/"reopen")
        for p in packet.iterdir():
            assert p.read_bytes()==(root/"reopen"/p.name).read_bytes()
        print("PASS reopened packet regenerates all 7 artifacts byte-for-byte")

if __name__=="__main__":
    main()
