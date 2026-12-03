"""Independent V5 end-to-end check; optional argument points at a V4 lens.py checkout."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

def run(*args, env=None, stdin=None, expected=0):
    p=subprocess.run(args,env=env,input=stdin,text=True,capture_output=True)
    assert p.returncode==expected,(p.returncode,p.stderr)
    return p

def replay(r):
    current={x["id"]:x["initial"] for x in r["rows"]}
    for s in r["rounds"]:
        old={i:g["label"] for g in s["before"] for i in g["ids"]}
        new={i:g["label"] for g in s["after"] for i in g["ids"]}
        assert old.keys()==new.keys() and all(current[i]==v for i,v in old.items())
        current.update(new)
    assert current=={x["id"]:x["final"] for x in r["rows"]}
    return current

def pandoc(lib,style,selection):
    md="---\nsuppress-bibliography: true\n---\n\n"+"\n\n".join("[@"+k+"]" for k in selection)
    result=run("pandoc","-f","markdown","-t","plain","--wrap=none","--citeproc","--bibliography",lib,
               "--csl",style,stdin=md)
    return dict(zip(selection,result.stdout.rstrip().split("\n\n"),strict=True))

with TemporaryDirectory() as t:
    work=Path(t)
    saved=work/"saved.json"
    no=dict(os.environ, PATH=str(work/"absent"))
    group=Path("examples/group-library.json").resolve()
    ids=Path("examples/group-cited.json").resolve()
    style=Path("styles/editor.csl")
    cslhash=hashlib.sha256(style.read_bytes()).hexdigest()
    def analyze(lib,selected,*extra):
        run(sys.executable,"-B","lens.py","analyze",lib,selected,*extra,"--format","json","-o",saved)
        return json.loads(saved.read_text())
    def show(path):
        return run(sys.executable,"-B","lens.py","show",path,env=no).stdout
    for label, fixture in [("field",json.loads(group.read_bytes())),("style",[
        {"id":k,"type":"book","title":k,"author":[{"family":"陳","given":g}],"issued":{"date-parts":[[2024]]}}
        for k,g in (("a","Jane"),("b","John"),("c","Mark"))])]:
        source=work/(label+".json");source.write_text(json.dumps(fixture))
        r=analyze(source,ids)
        exact=replay(r)
        selected=json.loads(ids.read_bytes())
        assert exact==pandoc(source,style,selected)
        opts=ET.parse(style)
        cs=opts.getroot().find("{http://purl.org/net/xbiblio/csl}citation")
        for attr in ("disambiguate-add-names","disambiguate-add-givenname","disambiguate-add-year-suffix"):
            cs.set(attr,"false")
        base=work/"baseline.csl";opts.write(base,encoding="utf-8")
        assert {row["id"]:row["initial"] for row in r["rows"]}==pandoc(source,base,selected)
        assert r["processor"]["style_sha256"]==cslhash and r["processor"]["engine"]=="Pandoc citeproc"
        assert r["processor"]["trace"]=={"field":"field-projection","style":"style-replay"}[label]
        assert all(v in show(saved) for v in exact.values())
        print(label,r["processor"],"operations",[s["operation"] for s in r["rounds"]],"replayed",exact)
    before=saved.read_bytes()
    fail=run(sys.executable,"-B","lens.py","analyze",group,ids,"--format","json","-o",saved,env=no,expected=2)
    assert saved.read_bytes()==before
    print("offline default",fail.returncode,fail.stderr.strip(),"existing report preserved")
    revised=work/"revision.json"
    array=json.loads(group.read_bytes());array[2]["author"][2]["family"]="Lane";revised.write_text(json.dumps(array))
    for verb,inputs in [("analyze",[group,ids]),("compare",[group,revised,ids])]:
        run(sys.executable,"-B","lens.py",verb,*inputs,"--engine","local","--format","json","-o",saved,env=no)
        r=json.loads(saved.read_text())
        procs=[x["processor"] for x in (r["before"],r["after"])] if verb=="compare" else [r["processor"]]
        assert all(x=={"engine":"local","trace":"unverified-estimate"} for x in procs)
        assert "未经 citeproc 核对" in show(saved)
        print("offline local",verb,procs,show(saved).splitlines()[1])
    run(sys.executable,"-B","lens.py","compare",group,revised,ids,"--format","json","-o",saved)
    exact=json.loads(saved.read_bytes());assert [x["id"] for x in exact["changes"]]==["c"]
    assert replay(exact["before"])["a"]==replay(exact["after"])["a"]
    assert "citeproc" in show(saved)
    print("exact compare",[(x["id"],x["edited"]) for x in exact["changes"]],"offline reopen",show(saved).splitlines()[1])
    for older in ([Path(sys.argv[1]).parent/"examples"/name for name in ("report.json","impact.json")] if len(sys.argv)>1 else []):
        orig=Path(older).read_bytes()
        reopened=show(older)
        assert "citeproc" not in reopened.lower() and Path(older).read_bytes()==orig
        print("legacy",older,"reopened",reopened.splitlines()[0],"no provenance attributed")
    if len(sys.argv)>1:
        run(sys.executable,"-B",sys.argv[1],"analyze",group,ids,"--format","json","-o",saved,env=no)
        old=json.loads(saved.read_bytes());assert "processor" not in old
        out=show(saved)
        assert "Jan van Meer" in out and "citeproc" not in out.lower()
        print("V4 wrong-label archive reopened as saved",out.splitlines()[:2])
