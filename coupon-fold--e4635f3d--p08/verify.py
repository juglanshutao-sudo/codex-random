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
def run(*args,ok=True,code=None):
    r=subprocess.run([sys.executable,"-B",str(ROOT/"fold.py"),*map(str,args)],capture_output=True,text=True)
    if code is None:
        assert (r.returncode==0)==ok,(args,r.stdout,r.stderr)
    else:
        assert r.returncode==code,(args,r.stdout,r.stderr)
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
            notes=svg.findall(".//{*}g[@id='INSPECTION_NOTES']/{*}text")
            assert len(notes)==len(p["bends"])
            for note,b in zip(notes,p["bends"]):
                assert b["id"] in note.text and f'{b["x"]:.3f} mm' in note.text
                assert ("↑" if b["turn"]>0 else "↓") in note.text
            assert (out/"sheet.html").is_file()
            assert len(list(csv.DictReader((out/"bends.csv").open())))==len(centers)
            assert (out/"calibration.lock.json").read_bytes()==lock.read_bytes()
            assert "已存在" in run("unfold",lock,EX/(case+".json"),out,ok=False)
            print(f"PASS {case}: length {n:.8f} mm, centers {[round(x,7) for x in centers]}, physical SVG and CSV")
        # Preserve old plans with inferred physical labels, enforce explicit
        # mappings and allow a whole-section mirror with its mapping reversed.
        conflict=read(EX/"face-conflict.json")
        path=root/"faces.json"
        for explicit in (True,False):
            p=copy.deepcopy(conflict)
            if not explicit: del p["inside_faces"]
            write(path,p)
            err=run("unfold",lock,path,root/"conflict",ok=False)
            assert "B2 板面冲突" in err and not (root/"conflict").exists()
        mirror=read(EX/"offset.json")
        for b in mirror["bends"]: b["turn"]*=-1
        mirror["inside_faces"]={"positive":"B inside","negative":"A inside"}
        write(path,mirror)
        run("unfold",lock,path,root/"mirror")
        close(read(root/"mirror"/"result.json")["length"],read(root/"offset"/"result.json")["length"])
        # A separately calibrated 60° positive bend on the same physical face.
        cfg=read(EX/"config.json");cfg["conditions"][1]["face"]="A inside"
        write(root/"samecfg.json",cfg)
        (root/"samecsv").write_text((EX/"coupons.csv").read_text().replace("B inside","A inside"))
        fresh=root/"same.lock";run("lock",root/"samecfg.json",root/"samecsv",fresh)
        conflict["bends"][1]["face"]="A inside";write(path,conflict)
        run("unfold",fresh,path,root/"right-same")
        assert all(b["turn"]>0 for b in read(root/"right-same"/"result.json")["bends"])
        conflict["bends"][1]["turn"]=-60;del conflict["inside_faces"];write(path,conflict)
        assert "B2 板面冲突" in run("unfold",fresh,path,root/"bad-reverse",ok=False)
        print("PASS V2 physical faces: reject inconsistent same and reverse turns, valid +90/+60 same side, +90/-60, mirrored sheet, labeled SVG")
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
        packet=root/"offset"
        measured=read(EX/"firstoff-offset.json")
        record=root/"firstoff.json"
        checked=run("firstoff",packet,EX/"firstoff-offset.json",code=3)
        assert "L1、L2" in checked and "+0.01895 mm" in checked
        measured["actual"]["legs"]=[35,24,36]
        write(record,measured)
        assert "各项读数落在" in run("firstoff",packet,record)
        inch=copy.deepcopy(measured);inch["unit"]="in"
        for key in ("t","blank"): inch["actual"][key]/=25.4
        inch["actual"]["legs"]=[v/25.4 for v in inch["actual"]["legs"]]
        for b in inch["actual"]["bends"]: b["r"]/=25.4
        for k in ("leg","blank","t","r"):inch["tolerances"][k]/=25.4
        write(record,inch)
        assert "3.15800 mm" in run("firstoff",packet,record)
        assert "与该尺寸包" in run("firstoff",root/"single",record,code=2)
        measured["actual"]["bends"][1]["tool"]="other"
        write(record,measured)
        diag=run("firstoff",packet,record,code=3)
        assert "暂停归因" in diag and "实测减预测" not in diag
        assert "无法完成" in run("firstoff",packet,packet/"firstoff-template.json",code=2)
        public=subprocess.run([sys.executable,"-B",str(ROOT/"published_check.py")],check=True,capture_output=True,text=True)
        assert "3.62000 mm" in public.stdout and "4.58000 mm" in public.stdout
        print("PASS V3 first article: compensating leg errors, correct result, mixed units, bound job, invalid labels with withheld attribution, empty template, single published coupon")
        # Rebuild from exported inputs in a clean directory after original files are gone.
        packet=root/"offset";lock.unlink()
        run("unfold",packet/"calibration.lock.json",packet/"plan.json",root/"reopen")
        for p in packet.iterdir():
            assert p.read_bytes()==(root/"reopen"/p.name).read_bytes()
        print(f"PASS reopened packet regenerates all {len(list(packet.iterdir()))} artifacts byte-for-byte")

if __name__=="__main__":
    main()
