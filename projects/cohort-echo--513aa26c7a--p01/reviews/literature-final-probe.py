"""Run from the selected project root using python -B path/to/this/probe.py."""
import csv
import gzip
import json
from collections import Counter
from pathlib import Path
from subprocess import check_output
import sys
from tempfile import TemporaryDirectory

p=Path.cwd()
with TemporaryDirectory() as tmp:
    work=Path(tmp)
    def run(name,*args):
        d=work/name
        check_output([sys.executable,"-B",p/"echo.py",*args,"--out",d])
        return d
    d=run("grid","grid")
    for f in sorted(d.iterdir()):
        assert f.read_bytes()==(p/"evidence/v3/grid"/f.name).read_bytes()
    with (d/"cases.csv").open() as stream: cases=list(csv.DictReader(stream))
    with gzip.open(d/"raw.csv.gz","rt") as stream: nraw=sum(1 for _ in csv.DictReader(stream))
    print("cases",len(cases),"raw cells",nraw)
    for pure in (True,False):
        subset=[r for r in cases if bool(r["truth"])==pure]
        for method in ("residual","first_whipple"):
            choices=Counter(r[method] for r in subset)
            errors=[r for r in subset if pure and r[method] not in (r["truth"],"ambiguous")]
            print("unique",pure,method,choices,"wrong",len(errors) if pure else None)
            if pure and method=="residual":
                print("wrong cases",[r["case"] for r in errors])
                assert len(errors)==3 and all((r["gap"],r["sampling"])==("5","0.65") for r in errors)
    for age in (23,62):
        s=json.loads((run("edge"+str(age),"analyze",p/f"reviews/repro-age{age}.csv")/"summary.json").read_text())
        print("edge",age,s["diagnosis"],s["reason"])
        assert s["diagnosis"]=="ambiguous"
    blank=work/"blank.csv"
    with blank.open("w") as f:
        w=csv.writer(f)
        w.writerow(["year","age","count"])
        for yr in (2000,2001):
            for age in range(21,65):
                w.writerow([yr,age,0 if yr==2000 else 107+({1:30,2:-30}.get(age%5,0))])
    s=json.loads((run("zero","analyze",blank)/"summary.json").read_text())
    print("empty first",s["whipple"]["2000"]["index"],[v["share"] for v in s["digit_profile"]["2000"]],s["diagnosis"])
    assert s["whipple"]["2000"]["index"] is None and all(v["share"] is None for v in s["digit_profile"]["2000"])
    s=json.loads((run("digits","analyze",p/"evidence/v3/non05.csv")/"summary.json").read_text())
    print("non05",s["diagnosis"],s["whipple"]["2000"]["index"],[(x["digit"],x["count"]) for x in s["digit_profile"]["2000"]])
