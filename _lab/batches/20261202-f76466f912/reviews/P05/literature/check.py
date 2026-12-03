"""Run with the reviewed project as the working directory."""
import csv,json,pathlib,subprocess,tempfile
def run(route,cmd,*args):
    return subprocess.run(["python","-B","station.py",str(route),cmd,*map(str,args)],capture_output=True,text=True)
def read(route,cmd,*args):
    r=run(route,cmd,*args)
    assert r.returncode==0,r.stderr
    return json.loads(r.stdout)
mo="examples/missouri.json"
print("published equation",read(mo,"forward","60.3")["results"])
print("section pair",read(mo,"distance","185+40","185+50","--section","S02","--end-section","S01")["results"])
with tempfile.TemporaryDirectory() as tmp:
    path=pathlib.Path(tmp)
    order=path/"order.csv"
    order.write_text(run(mo,"batch","examples/work-order.csv").stdout)
    with order.open(newline="") as f:
        rows=list(csv.DictReader(f))
    print("saved and reopened",len(rows),"rows",len(rows[0]),"columns",sorted({r["status"] for r in rows}))
    order.write_text(pathlib.Path("examples/work-order.csv").read_text()+"bad,forward,invalid,,,\n")
    b=run(mo,"batch",order)
    assert b.returncode==2 and b.stdout==""
    print("atomic rejection",b.returncode,b.stderr.strip())
    route=path/"turn.json"
    route.write_text(json.dumps(dict(name="Turn",unit="m",interval=100,length="7",start="-2",direction="inc",equations=[dict(raw="3",back="1",ahead="1",direction="dec"),dict(raw="5",back="-1",ahead="4",direction="inc")])))
    print("three segments",len(read(route,"inspect")["sections"]))
    oracle={i:set() for i in range(-4,8)}
    for raw in range(8):
        possible=set()
        if raw<=3: possible.add(raw-2)
        if 3<=raw<=5: possible.add(4-raw)
        if raw>=5: possible.add(raw-1)
        for station in possible:oracle[station].add(raw)
        for r in read(route,"forward",raw)["results"]:
            assert raw in {int(a["raw"]) for a in read(route,"inverse","--",r["station"])["results"]}
    for station,expected in oracle.items():
        rows=read(route,"inverse",station)["results"]
        assert {int(r["raw"]) for r in rows if "raw" in r}==expected
    print("8 raw positions/12 labels verified")
    route.write_text(json.dumps(dict(name="high",unit="ft",interval=100,length="2",start="99999999999999",direction="inc",equations=[])))
    m=read(route,"forward","1")["results"][0]["station"]
    r=run(route,"inverse",m)
    print("boundary",m,r.returncode,r.stderr.strip() or r.stdout)
