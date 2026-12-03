import csv,json,subprocess,sys
from decimal import Decimal as D, localcontext
with localcontext() as ctx:
    ctx.prec=110
    qa=qx=D(0)
    trajectory=[]
    for t in range(2001):
        trajectory.append((qa,qx))
        qa=D(".4")+D(".6")*qa**2
        qx=D(".3")+D(".5")*qx+D(".1")*(qx**3+qx**4)
    for row in csv.DictReader(open("demo/reversal.csv")):
        t,n=int(row["t"]),int(row["founders"])
        qa,qx=trajectory[t]
        for col,val in [("A_cumulative",qa**n),("X_cumulative",qx**n),("X_minus_A_pp",100*(qx**n-qa**n))]:
            assert abs(D(row[col])-val)<D("1e-16")
    r=json.loads(subprocess.check_output([sys.executable,"lineage.py","compare","examples/rank-reversal.json","--generations","2000","--founders","64","--format","json"]))["laws"]
    for t,(a,x) in enumerate(trajectory):
        av,xv=(D(r[k]["rows"][t]["by"]) for k in ("A","X"))
        assert abs(av-a**64)<=abs(av)*D("5e-18") and abs(xv-x**64)<=abs(xv)*D("5e-18")
        assert (xv>av)==(t>=4)
    print("63 research rows matched to 1e-16; 64 founders across 2001 horizons matched, switch at 4")
    for t in (3,4,2000):
        print(t,r["A"]["rows"][t]["by"],r["X"]["rows"][t]["by"])
