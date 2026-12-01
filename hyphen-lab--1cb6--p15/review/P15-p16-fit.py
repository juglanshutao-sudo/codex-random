"""Probe real TeX, tagged training and occupied columns via normal CLI."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

p=Path(sys.argv[1]).resolve()
def cli(*args):
    return subprocess.run([sys.executable,"-B",str(p/"hyphen_lab.py"),*map(str,args)],capture_output=True,text=True)
def run(*args):
    r=cli(*args);assert r.returncode==0,(r.stdout,r.stderr)
    return r.stdout
def parse(label):
    i=0;cuts=[]
    for c in label:
        if c=="-":cuts.append(i)
        else:i+=1
    return cuts
with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    words=["hyphenation","representation","associate","programming","investigatory","mathematics"]
    tex="\\lefthyphenmin=2 \\righthyphenmin=3\n"+"\n".join("\\showhyphens{"+w+"}" for w in words)+"\n\\end\n"
    (tmp/"reference.tex").write_text(tex)
    result=subprocess.run(["tex","-interaction=nonstopmode","reference.tex"],cwd=tmp,capture_output=True,text=True,check=True)
    log=(tmp/"reference.log").read_text()
    official=[line.split()[-1] for line in log.splitlines() if line.startswith("[] ") and "tenrm" in line]
    assert len(official)==6,log
    for w,e in zip(words,official):
        fitted=json.loads(run("fit",w,"7"))
        cuts=[i for i in parse(fitted["plain_tex"]) if i>=2 and len(w)-i>=3]
        assert cuts==parse(e),(w,fitted,e)
    print(result.stdout.splitlines()[0])
    print("six actual TeX showhyphens forms:",*official)
    word="Hyphenation"
    for width in (2,3,7,8,11):
        for engine in ("agree","model"):
            r=json.loads(run("fit",word,width,"--engine",engine))
            learned=set(parse(r["candidate"]))
            available=learned&set(parse(official[0])) if engine=="agree" else learned
            available={i for i in available if i>=2 and len(word)-i>=3 and i+1<=width}
            at=max(available) if available else 0
            expected=(word,"") if width>=len(word) else ((word[:at]+"-",word[at:]) if at else ("",word))
            assert (r["line"],r["next_line"])==expected,(r,expected)
            assert len(r["line"])<=width
    print("fit agree/model: boundary widths 2,3,7,8,11 consume the hyphen column; rightmost split matches")
    labels=tmp/"labels.txt";out=tmp/"model.json"
    labels.write_text("# house style\nquas-iverd-ant\nQUAS-IVERD-ANT\n")
    run("train","--labels",labels,"--output",out)
    r=json.loads(run("fit","Quasiverdant",5,"--model",out))
    assert (r["line"],r["next_line"],r["engine"])==("Quas-","iverdant","人工勘误"),r
    prior=out.read_bytes()
    labels.write_text("quas-iverd-ant\nqua-si-ver-dant\n")
    conflict=cli("train","--labels",labels,"--output",out)
    assert conflict.returncode!=0 and out.read_bytes()==prior and "2" in conflict.stderr
    conflict=cli("correct","hy-phen","hyp-hen","--output",out)
    assert conflict.returncode!=0 and out.read_bytes()==prior
    bad=cli("correct","hy-phen","HY-PHEN","--output",out)
    assert bad.returncode==0
    print("labels-file override honored in fit, duplicate identical labels accepted, conflicting file and CLI corrections leave old bytes intact")
    val=json.loads(run("evaluate"))
    print("Plain TeX and agreement:",[(k,val[k]["precision"],val[k]["recall"],val[k]["f1"]) for k in ("plain_tex","agreement")])
