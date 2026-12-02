from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run
import sys,json,xml.etree.ElementTree as ET,hashlib
here=Path.cwd()
def invoke(name, depth, *args, ok=True):
    r=run([sys.executable,"-B","sprigtrace.py",str(name),"-d",str(depth),*map(str,args)],text=True,capture_output=True)
    assert r.returncode==(0 if ok else 2),(r.returncode,r.stderr)
    if not ok:
        print("exit 2",r.stderr.strip());return
    return json.loads(r.stdout)
with TemporaryDirectory() as tmp:
    root=Path(tmp)
    dest=root/"result.svg"
    example=Path("examples/fen-plume.sprig")
    data=invoke(example,4,"--stroke",128,"-o",dest)
    article=ET.parse(dest)
    segment=next(e for e in article.iter() if e.get("id")=="stroke-128")
    print("Actual highlighted plume",data["selection"]["number"],segment.get("data-source"),[(q["generation"],q["line"],q["column"]) for q in data["selection"]["ancestry"]])
    assert dest.read_bytes()==Path("examples/fen-plume.svg").read_bytes()
    # Counterfactual remove second right-hand F of a doubling rule in my own temp grammar.
    g=root/example.name
    g.write_text(example.read_text().replace("rule F -> FF","rule F -> F"))
    revised=invoke(g,4,"--stroke",4)
    print("Single F changes plume count",data["strokes"],revised["strokes"])
    # Across production boundaries: A opens branch, B closes it, f advances without ink.
    g=root/"cross.sprig"
    g.write_text("axiom ABF\nheading 0\nangle 90\nrule A -> F[+fF\nrule B -> ]\n")
    row=invoke(g,2,"--stroke",2,"-o",dest)
    assert row["strokes"]==3 and row["selection"]["level"]==1 and row["selection"]["site"]=="4:15"
    assert all(abs(a-b)<1e-8 for a,b in zip(row["selection"]["start"],[1,1]))
    assert all(abs(a-b)<1e-8 for a,b in zip(row["selection"]["end"],[1,2]))
    assert row["final_position"]==[2,0]
    print("split-rule branch",row["strokes"],row["final_position"],row["selection"])
    good=dest.read_bytes()
    def reject(source,depth,*args):
        g.write_text(source)
        invoke(g,depth,"-o",dest,*args,ok=False)
        assert dest.read_bytes()==good
    reject("axiom X\nrule X -> XX\n",64)
    reject("axiom "+"X"*16000+"\nrule X -> X\n",64)
    reject("axiom A\nrule A -> ]\n",1)
    reject("axiom F\n"+"#"*65529,0)
    reject("axiom F\n",0,"--stroke",2)
    g.write_text("axiom A\nrule A -> \n")
    erased=invoke(g,64)
    print("erasure",erased["strokes"],erased["terminals"],erased["visits"])
    assert (erased["strokes"],erased["terminals"],erased["visits"])==(0,0,1)
    print("prior SVG survived all five diagnostics",hashlib.sha256(good).hexdigest())
    # Width of a normal descriptive filename used as a plate title.
    long=root/"winter-willow-with-long-windblown-branches.sprig"
    long.write_text("axiom F\n")
    invoke(long,0,"-o",dest)
    svg=ET.parse(dest)
    title=next(e for e in svg.iter() if e.tag.endswith("text") and e.get("y")=="98")
    title.set("id","titlemeasure")
    measured=root/"measure.svg"
    svg.write(measured,encoding="unicode")
    q=run(["inkscape",str(measured),"--query-id=titlemeasure","--query-x","--query-width"],capture_output=True,text=True)
    print("title query on 800-unit canvas",q.stdout.strip())
