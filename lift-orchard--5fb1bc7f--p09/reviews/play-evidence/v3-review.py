"""Run from the V3 project root."""
import csv, json, subprocess, tempfile
from pathlib import Path

def cli(*args, rc=0):
    r=subprocess.run([str(s) for s in args],capture_output=True,text=True)
    assert r.returncode==rc, (args,r)
    return r.stdout.strip() or r.stderr.strip()

with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp); inp=d/"p.json";cert=d/"c.json";sheet=d/"f.csv"
    cases=(([0],251,128,251**128),([-3*251**128],251,128,251**128),([251**127],251,128,0))
    poly=[1]
    for i in range(8): # (x)_8 is divisible by 8!, hence 64 on all signed integers.
        coeff=[0]*(len(poly)+1)
        for j,c in enumerate(poly):
            coeff[j]-=i*c;coeff[j+1]+=c
        poly=coeff
    for a,p,e,want in [*cases,(poly,2,6,64),([4,*poly[1:]],2,6,0)]:
        inp.write_text(json.dumps(dict(coefficients=a,prime=p,exponent=e)))
        cli("./run","solve",inp,"--budget","0","-o",cert)
        assert json.loads(cert.read_text())["status"]=="partial"
        cli("./run","resume",cert,"--budget","1","-o",cert)
        cli("python3","-B","checker.py",cert,"--problem",inp)
        obj=json.loads(cert.read_text());assert obj["format"]=="lift-orchard/cover-1" and obj["root_count"]==want
        bounds=json.loads(cli("./run","count",cert));assert bounds["exact"] and bounds["lower"]==bounds["upper"]==want
        cli("./run","export",cert,"--layout","families","-o",sheet)
        rows=list(csv.DictReader(sheet.open()))
        assert ([int(r["count"]) for r in rows]==([want] if want else []))
        print("p,e =",p,e,"degree",len(a)-1,"constant mod",int(a[0]%p**e != 0),"root count",want,"certificate bytes",cert.stat().st_size,"first empty level",obj["coverage"]["first_empty_level"])
        if p==251 and e==128 and a==[251**127]:assert obj["coverage"]["first_empty_level"]==128
        if p==2 and a[0]==4:assert obj["coverage"]["first_empty_level"]==3
        obj["root_count"]+=1;cert.write_text(json.dumps(obj));cli("./run","verify",cert,rc=2)
    poly[1]+=1
    inp.write_text(json.dumps(dict(coefficients=poly,prime=2,exponent=6)))
    cli("./run","solve",inp,"--budget","40","-o",cert);obj=json.loads(cert.read_text())
    assert obj["format"]=="lift-orchard/1" and obj["status"]=="complete"
    cli("./run","export",cert,"-o",sheet)
    assert [int(row["residue"]) for row in csv.DictReader(sheet.open())]==[0]
    print("(x)_8+x mod 64: tree fallback, only root 0; all five forged counts rejected")
    old=Path('/tmp/review-play-5fb1-frozen/P09')
    if old.exists():
        cli(old/"run","solve","examples/singular.json","--budget","4","-o",cert)
        cli("./run","resume",cert,"--budget","3","-o",cert);cli("./run","verify",cert)
        assert json.loads(cli("./run","count",cert))["lower"]==4
        print("actual V1 incomplete certificate reopened in V3 with 3 units -> exact 4.")
