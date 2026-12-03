"""Recompute stored polynomial via differences in the power basis, including subnormals."""
from fractions import Fraction as F
import json, math, subprocess, sys, csv
from pathlib import Path
def decode(s):
    if "0x" in s:
        a,b=s.split("/");return F(int(a,16),int(b,16))
    return F(s)
for a in map(F,["1/3","2/7"]):
    n=20;t=F.from_float(float.fromhex("0x1p-1074"))
    values=[F(float((-a)**(n-i)*(1-a)**i)) for i in range(n+1)]
    coeff=[]
    while values:
        coeff.append(math.comb(n,len(coeff))*values[0])
        values=[y-x for x,y in zip(values,values[1:])]
    q=sum(v*t**i for i,v in enumerate(coeff));p=(t-a)**n
    proc=subprocess.run([sys.executable,"-B","ledger.py","point","--root",str(a),"--degree","20","--t-hex","0x1p-1074"],capture_output=True,check=True)
    for name,row in json.loads(proc.stdout).items():
        assert decode(row["q"])==q and decode(row["p"])==p
        assert decode(row["evaluation"])+decode(row["storage"])==decode(row["total"])
        print(a,name,"stored denominator bits",q.denominator.bit_length(),"exact identity holds")
rows=[r for r in csv.DictReader(Path("evidence/v3/precision.csv").open()) if r["digits"]=="272"]
print("maximum tested precision",len(rows),"stored mismatches",sum(r["sign_y"]!=r["sign_q"] for r in rows),"original mismatches",sum(r["sign_y"]!=r["sign_p"] for r in rows))
assert len(rows)==380 and all(r["sign_y"]==r["sign_q"] for r in rows) and sum(r["sign_y"]!=r["sign_p"] for r in rows)==69
