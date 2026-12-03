"""Read the CLI in both modes and recalculate literal prefix probabilities."""
from fractions import Fraction as F
import json
import subprocess
import sys

for ranks in ("ABCD ABCD ACBD ACDB","GABCDEF BCDEFGA AGBEDFC CDEFGAB EFABCDG ABCDEFG BCDGAEF"):
    rows=ranks.split();n=len(rows);result=json.loads(subprocess.check_output([sys.executable,"draw.py",*rows,"--json"]))
    human=subprocess.check_output([sys.executable,"draw.py",*rows],text=True).splitlines()
    for name in ("PS","RSD"):
        first=next(i+1 for i,line in enumerate(human) if line.split()==[name,*"ABCDEFG"[:n]])
        for j,q in enumerate(result[name]["matrix"]):
            assert human[first+j].split()==[str(j+1),*q]
    deltas=[]
    for j,rank in enumerate(rows):
        deltas.append([sum(F(result['PS']['matrix'][j][ord(x)-65])-F(result['RSD']['matrix'][j][ord(x)-65]) for x in rank[:k]) for k in range(1,n+1)])
    assert [[str(x) for x in row] for row in deltas]==result["comparison"]["ps_minus_rsd_by_cutoff"]
    print(n, "matrix rows readable",2*n,"plus",sum(x>0 for r in deltas for x in r),"minus",sum(x<0 for r in deltas for x in r),"trade present",bool(result['RSD']['trade']),"label",result['comparison']['relation'])
