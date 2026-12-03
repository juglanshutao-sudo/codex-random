"""python replay.py <directory containing projects> P05|P06|P07|P08"""
import copy, csv, hashlib, json, platform, subprocess, sys, tempfile
from pathlib import Path

slot = sys.argv[2]
p = next(Path(sys.argv[1]).resolve().glob("*--ad33--"+slot.lower()))
print(platform.platform(), sys.version, p.name)
for source in sorted(p.glob("*.py")):
    print(source.name, hashlib.sha256(source.read_bytes()).hexdigest())

def run(*args):
    print("$ python -B", *args)
    proc=subprocess.run([sys.executable,"-B",*map(str,args)],cwd=p,text=True,capture_output=True)
    print("exit",proc.returncode,proc.stderr.strip())
    return proc.stdout

def read(f):
    return json.loads(f.read_text())

def brief(rows):
    for r in map(json.loads,rows.splitlines()):
        print(r["tuid"],r["target_lang"],r["status"],[(x["code"],x.get("side"),x.get("paths")) for x in r["findings"]])

def drill(inp,cfg,label):
    print(run("decipher.py",inp,cfg,"--out",d/label))
    result=read(d/label/"report.json")
    print(result["status"],result.get("survivors"),result.get("message"))
    for g,item in result.get("groups",{}).items():
        print(g,[(c["actual_mm"],c["passed"]) for c in item["checks"]], (d/label/item["coords"]).read_text().strip())

def register(m,label):
    f=d/(label+".json")
    f.write_text(json.dumps(m))
    print(run("register.py",f,"examples/registration.json","--out",d/label))
    report=read(d/label/"report.json")
    print(report["pages"][0].get("reason"))
    return report

def weather(files,el,interval,more,label):
    print(run("station_silence.py",*files,*el,"--start",interval[0],"--end",interval[1],*more,"--out",d/label))
    if not (d/label).exists():
        return
    print((d/label/"station_summary.csv").read_text(),(d/label/"events.jsonl").read_text(),
          (d/label/"insufficient_coverage.csv").read_text())
    if label=="leap":
        print((d/label/"gap_evidence.jsonl").read_text())

run("-m","unittest","discover","-s","tests","-v")
with tempfile.TemporaryDirectory() as temp:
    d=Path(temp)
    if slot=="P05":
        for cfg in ["measured","no-reference","wide-tolerance","disagreement"]:
            drill("examples/legacy.drl","examples/"+cfg+".json",cfg)
        drill("examples/unsupported.drl","examples/measured.json","unsupported")
        drill("examples/pcbnew-inch.drl","examples/pcbnew-inch.json","inch")
        f=d/"triangle.drl"
        f.write_text("M48\nMETRIC,LZ,00.000\nT01C0.3\n%\nT01\nX-01Y-01\nX02Y03\nY-01\nM30\n")
        cfg={"units":["mm"],"formats":[[2,3]],"pads":["left","right"],"references":[{"kind":"distance","lines":[6,7],"mm":"5","tolerance_mm":"0","source":"3-4-5 hand calculation"}]}
        conf=d/"cfg.json"
        conf.write_text(json.dumps(cfg))
        drill(f,conf,"triangle")
        raw=conf.read_text().replace('"tolerance_mm": "0"','"tolerance_mm": 0.0000001')
        conf.write_text(raw)
        drill(f,conf,"tiny")
        conf.write_text(raw.replace("0.0000001",'"0.0000001"'))
        drill(f,conf,"tiny-string")
    elif slot=="P06":
        brief(run("stitches.py","examples/parcel.tmx"))
        brief(run("stitches.py","examples/lights.tmx","--rules","examples/fr-rules.json"))
        run("stitches.py","examples/parcel.tmx","--target","fr","--format","csv","-o",d/"parcel.csv")
        print("CSV",[(r["tuid"],r["status"]) for r in csv.DictReader((d/"parcel.csv").open())])
        xml=(p/"examples/lights.tmx").read_text().split("  <body>")[0] + """<body>
        <tu tuid="tooltip"><tuv xml:lang="en"><seg>A<ph x="1">[tip:<sub><ph x="2">[N]</ph></sub>]</ph></seg></tuv>
        <tuv xml:lang="fr"><seg>A<ph x="1">[tip]</ph><ph x="2">[N]</ph></seg></tuv></tu>
        <tu tuid="open"><tuv xml:lang="en"><seg><bpt i="1" x="7">&lt;b&gt;</bpt>A<ept i="1">&lt;/b&gt;</ept></seg></tuv>
        <tuv xml:lang="fr"><seg><bpt i="4" x="7">&lt;b&gt;</bpt>A</seg></tuv>
        <tuv xml:lang="de"><seg><bpt i="7" x="07">&lt;b&gt;</bpt>A<ept i="7">&lt;/b&gt;</ept></seg></tuv></tu>
        </body></tmx>"""
        f=d/"check.tmx"
        f.write_text(xml)
        brief(run("stitches.py",f))
        f.write_text(xml[:-6])
        old=d/"old"
        old.write_text("previous audit")
        run("stitches.py",f,"-o",old)
        print("retained",old.read_text())
    elif slot=="P07":
        from PIL import Image
        m=read(p/"examples/manifest.json")
        rep=register(m,"original")
        filename=rep["pages"][0]["file"]
        page=read(d/"original"/filename)
        print("reopen ID",page["id"]==read(d/"original"/"manifest.json")["items"][0]["annotations"][0]["id"])
        boxes=[list(map(int,x["target"].split("xywh=")[1].split(","))) for x in page["items"]]
        display=Image.open(p/"examples/display.png").convert("L")
        count=[0]*len(boxes)
        missed=0
        for y0 in range(display.height):
            for x0 in range(display.width):
                if display.getpixel((x0,y0))>=120:
                    continue
                x,y=x0+20,y0+12
                hits=[i for i,(l,t,w,h) in enumerate(boxes) if l<=x<l+w and t<=y<t+h]
                missed+=not hits
                for i in hits:
                    count[i]+=1
        print("boxes",boxes,"text",[x["body"]["value"] for x in page["items"]],"counts",count,"missed",missed)
        anns=m["items"][0]["items"][0]["items"]
        orig=copy.deepcopy(anns[0])
        anns[0]["motivation"]=["painting"]
        register(m,"array-one")
        anns[0]["id"]+="-second"
        anns[0]["body"]["id"]+="-other.png"
        anns[0]["motivation"]=["painting","describing"]
        anns.insert(0,orig)
        register(m,"array-two")
    elif slot=="P08":
        for sub,interval,el in [("noaa",("2023-12-01","2024-02-29"),["--element","PRCP","--element","TMAX"]),("hand",("2023-12-29","2024-01-03"),["--element","PRCP"])]:
            base=p/"examples"/sub
            weather(sorted(base.glob("*.dly")),el,interval,["--coverage",base/"coverage.csv"],sub)
        A,B,C=["REVIEW0000"+s for s in "ABC"]
        def line(st,ym,values,el="PRCP"):
            return st+ym+el+"".join(f"{values.get(i,0):>5}   " for i in range(1,32))+"\r\n"
        raw=line(A,"202402",{28:-9999,29:-9999})+line(B,"202402",{29:-9999})+line(A,"202403",{})+line(B,"202403",{})
        f=d/"weather.dly"
        f.write_bytes(raw.encode())
        c=d/"coverage.csv"
        c.write_text(f"station,element,start,end\n{A},PRCP,2024-02-28,2024-03-01\n{B},PRCP,2024-02-29,2024-03-01\n")
        extra=["--coverage",c,"--station",A,"--station",B,"--station",C]
        for label, added in [("leap",""),("duplicate",line(A,"202402",{})),("other-duplicate",2*line(A,"202402",{},"TMAX"))]:
            f.write_bytes((raw+added).encode())
            weather([f],["--element","PRCP"],("2024-02-28","2024-03-01"),extra,label)
