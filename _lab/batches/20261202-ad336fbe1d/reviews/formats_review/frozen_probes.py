"""Independent second-round CLI probes; python frozen_probes.py tree P05|P06|P07|P08."""
import codecs
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile

root, slot = Path(sys.argv[1]).resolve(), sys.argv[2]
p = next(root.glob("*--ad33--"+slot.lower()))

def cli(*args, expect=0):
    print("$",p.name,"python -B",*args)
    r=subprocess.run([sys.executable,"-B",*map(str,args)],cwd=p,text=True,capture_output=True)
    print("exit",r.returncode,r.stderr.rstrip())
    assert r.returncode==expect, r.stdout
    return r.stdout

def load(f):
    return json.loads(f.read_text())

def lines(f):
    return list(map(json.loads,f.read_text().splitlines()))

with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    if slot=="P05":
        f=d/"line.drl"
        f.write_text("M48\nMETRIC\nT01C0.20\n%\nT01\nX0Y0\nX1000\nX3000\nX4000\nM30\n")
        cfg=d/"cfg.json"
        cfg.write_text('{"units":["mm"],"formats":[[2,3],[2,4],[2,5]],"pads":["left"],"references":[]}')
        def plan(label,tol,*extra,expect=0):
            cli("decipher.py",f,cfg,"--out",d/label,"--probe-tolerance-mm",tol,*extra,expect=expect)
            return load(d/label/"report.json")
        m=plan("all","0.01")["next_measurement"]
        print(m["status"],m["lines"],m["worst_remaining"],[x["squared_mm2"] for x in m["predictions"]])
        assert m["lines"]==[6,9] and m["worst_remaining"]==1 and m["examined_pairs"]==6
        assert set(x["distance_mm"] for x in m["predictions"])=={"4","0.4","0.04"}
        b=plan("touch","0.045","--probe-lines","6","7")["next_measurement"]
        print(b["status"],b["lines"],b["worst_remaining"])
        assert b["worst_remaining"]==2
        err=plan("wrong","0.01","--probe-lines","2","6",expect=2)
        print(err)
        cfg.write_text('{"units":["mm"],"formats":[[2,3],[2,4],[2,5]],"pads":["left"],"references":[{"kind":"distance","lines":[6,9],"mm":"0.40","tolerance_mm":0.01,"source":"review simulation"}]}')
        confirmed=plan("after","0.01")
        print(confirmed["status"],confirmed["survivors"],confirmed["next_measurement"]["status"])
        assert confirmed["status"]=="unique_geometry"
        cli("decipher.py","examples/shifted.drl","examples/no-reference.json","--out",d/"shift","--probe-tolerance-mm","0")
        shift=load(d/"shift/report.json")["next_measurement"]
        print("shift",shift["status"])
        assert shift["status"]=="identical_distances"
    elif slot=="P06":
        xml=('<?xml version="1.0" encoding="utf-16"?>\r\n<tmx version="1.4"><header srclang="en"/><body>\r\n'
             '<tu tuid="new"><tuv xml:lang="en"><seg>🐱<ph x="13"><sub><ph x="21">€</ph></sub></ph></seg></tuv>\r\n'
             '<tuv xml:lang="fr"><seg>猫É<ph x="13"/><ph x="21">€</ph></seg></tuv></tu>\r\n'
             '<tu tuid="plain"><tuv xml:lang="en"><seg><ph x="1"><sub>tooltip</sub></ph></seg></tuv>'
             '<tuv xml:lang="fr"><seg><ph x="1"/>tooltip</seg></tuv></tu></body></tmx>')
        raw=codecs.BOM_UTF16_BE+xml.encode("utf-16-be")
        f=d/"wide.tmx"; f.write_bytes(raw)
        a,b=map(json.loads,cli("stitches.py",f,"--locations").splitlines())
        assert a["status"]=="difference" and b["status"]=="pass"
        finding,=a["findings"]
        for key in ("source_locations","target_locations"):
            loc=finding[key][0]
            spelling='<ph x="21">'
            assert raw[loc["byte"]:].decode("utf-16-be").startswith(spelling)
            assert xml.splitlines()[loc["line"]-1][loc["column"]-1:].startswith(spelling)
            print(key,loc)
        res=list(csv.DictReader(io.StringIO(cli("stitches.py",f,"--locations","--format","csv"))))
        assert json.loads(res[0]["findings"])==a["findings"]
        print("anchored",finding["code"],"pure text",b["status"],"CSV locations identical")
    elif slot=="P07":
        config="examples/structured/registration.json"
        m=load(p/"examples/structured/manifest.json")
        source=m["items"][1]["items"][0]["items"][0]["target"]
        source["selector"]["value"]="xywh=pixel:31,15,125,410"
        def generate(name,expect=0):
            f=d/(name+".json");f.write_text(json.dumps(m))
            cli("register.py",f,config,"--out",d/name,expect=expect)
            result=load(d/name/"report.json")
            print(result["totals"],[x.get("reason") for x in result["pages"]])
            return result
        result=generate("bundle")
        ids=set()
        for n,rec in enumerate(result["pages"]):
            page=load(d/"bundle"/rec["file"])
            x,y=[(20,12),(31,15)][n]
            got=[list(map(int,a["target"].split("#xywh=")[1].split(","))) for a in page["items"]]
            expected=[[x+83,y+80,21,330],[x+33,y+82,21,328]]
            assert got==expected
            ids.update(a["id"] for a in page["items"])
            print("Canvas",n+1,got)
        assert len(ids)==4
        source["selector"]["refinedBy"]={"type":"SvgSelector","value":"<svg/>"}
        result=generate("restricted",expect=3)
        assert result["totals"]["written"]==2 and result["totals"]["pending_pages"]==1
    elif slot=="P08":
        stations=["TEST000000"+s for s in "ABCD"]
        gaps=[set(range(1,8)),set(range(1,8)),{1,2,4,5,6},set()]
        f=d/"days.dly"
        f.write_text("".join(s+"202403PRCP"+"".join(f"{(-9999 if k in bad else 0):>5}   " for k in range(1,32))+"\n" for s,bad in zip(stations,gaps)))
        fixed=[f,"--element","PRCP","--start","2024-03-01","--end","2024-03-07","--min-days","2","--min-stations","2","--assume-window"]
        cli("station_silence.py",*fixed,"--leave-one-out","--out",d/"whole")
        analysis,=lines(d/"whole/station_sensitivity.jsonl")
        for i,r in enumerate(analysis["station_removals"]):
            args=[arg for s in stations if s!=r["removed"] for arg in ("--station",s)]
            cli("station_silence.py",*fixed,*args,"--out",d/str(i))
            actual=[(e["start"],e["end"],e["left_boundary"],e["right_boundary"]) for e in lines(d/str(i)/"events.jsonl")]
            trail=[(e["start"],e["end"],e["left_boundary"],e["right_boundary"]) for e in r["fragments"] if e["reportable"]]
            print(r["removed"],r["outcome"],r["reported_days"],trail)
            assert trail==actual
            assert (r["outcome"],r["reported_days"])==(("split",5) if i<2 else ("unchanged",7))
    print("PASS",slot)
