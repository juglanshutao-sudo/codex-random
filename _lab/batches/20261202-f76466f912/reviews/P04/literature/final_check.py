import csv,json,pathlib,subprocess,tempfile
from fractions import Fraction
def run(cmd):return subprocess.run(["python","-B","mirror.py",*map(str,cmd)],capture_output=True,text=True)
with tempfile.TemporaryDirectory() as td:
    p=pathlib.Path(td)/"data.csv"
    p.write_text("time,status\n0,C\n100,C\n")
    a=json.loads(run(["analyze",p,"--json"]).stdout)
    print("complete C",a["observed_median_midpoint"],a["observed_lower"],a["corrected_median"])
    for src,m in [("examples/equivalent.csv",1),("examples/equivalent.csv",9),("examples/equivalent.csv",50000),("examples/finite-bounds.csv",3)]:
        q=run(["bounds",src,"--median",m,"--json","--horizon","30"])
        if q.returncode:
            print("range rejection",src,m,q.stderr.strip()); continue
        g=json.loads(q.stdout); rr=g["witnesses"];cc=sorted(v["C_target"] for v in rr)
        assert cc[(len(cc)-1)//2]==m
        for v in rr:
            t,c=v["T_target"],v["C_target"]
            assert min(t,c)==v["time"] and ("E" if t<=c else "C")==v["status"]
        for row in g["survival"]:
            for suf,bound in [("short","G_min"),("late","G_max")]:
                assert Fraction(sum(v["C_"+suf]>row["time"] for v in rr),len(rr))==Fraction(row[bound])
        print(src,"median bounds",g["median_lower"],g["median_upper"],"target",m,"verified",len(rr),"subjects")
    out=pathlib.Path(td)/"study"
    result=run(["study","--event","standard","--censor","routine","--width",1,"--mode","independent","--n",4,"--reps",3,"--out",out])
    assert result.returncode==0
    with (out/"replicates.csv").open() as f:rows=list(csv.DictReader(f))
    print("replicates observed/lower/oracle",[(r["observed"],r["observed_lower"],r["oracle"]) for r in rows])
