"""Run from the project directory, optionally specifying another snapshot."""
import csv
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

project = Path(sys.argv[1] if len(sys.argv)>1 else ".").resolve()
with TemporaryDirectory() as temp:
    work = Path(temp)
    def call(name,*args):
        dest=work/name
        subprocess.run([sys.executable,"-B",project/"echo.py",*args,"--out",dest],
                       check=True,capture_output=True)
        return json.loads((dest/"summary.json").read_text())
    def imported(name,gap,f):
        path=work/(name+".csv")
        with path.open("w") as out:
            w=csv.writer(out)
            w.writerow(["year","age","count"])
            for t in (0,gap):
                for a in range(21,65):
                    w.writerow([2000+t,a,f(t,a)])
        return call(name,"analyze",path)
    for name,func,expected in (("flat",lambda t,a: 83,100),("heaped",lambda t,a: 415 if a%5==0 else 0,500)):
        s=imported(name,1,func)
        print(name,s["whipple"]["2000"])
        assert s["whipple"]["2000"]["index"]==expected
    for name,gap,shifted in (("age",1,False),("cohort",1,True),("alias",5,True)):
        s=imported(name,gap,lambda t,a:{2:143,3:63}.get((a-(t if shifted else 0))%5,103))
        print(name,"Whipple",[r["index"] for r in s["whipple"].values()],
              s["diagnosis"],s["reason"],s["scores"],"edges",
              s["edges"]["entering_population_second"],s["edges"]["exiting_population_first"])
        assert s["diagnosis"]=={"age":"age_locked","cohort":"cohort_locked","alias":"ambiguous"}[name]
    for mode in (False,True):
        name="sim"+str(mode)
        result=call(name,"simulate","--gap","2","--rounding","1/4","--base","36",
                    *(["--matched"] if mode else []))
        print("matched",mode,result["diagnosis"])
    def first(world):
        with (work/world/"observed.csv").open() as inp:
            return {r["age"]:r["count"] for r in csv.DictReader(inp) if r["year"]=="2010"}
    print("first identical",first("simTrue")==first("simFalse"),len(first("simTrue")))
    assert first("simTrue")==first("simFalse")
