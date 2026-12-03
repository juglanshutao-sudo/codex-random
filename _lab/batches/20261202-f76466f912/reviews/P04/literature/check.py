"""Usage: from reviewed project, python /path/to/check.py"""
import json
import subprocess
from tempfile import TemporaryDirectory
from pathlib import Path
from fractions import Fraction

def analyze(data, path):
    path.write_text("time,status\n"+"".join(f"{x},{d}\n" for x,d in data))
    return json.loads(subprocess.check_output(["python","-B","mirror.py","analyze",str(path),"--json"]))

with TemporaryDirectory() as tmp:
    path = Path(tmp)/"observed.csv"
    for pairs in ([(1,1),(1,1),(3,2),(3,3)],[(1,9),(1,9),(3,2),(3,9)]):
        data = [(min(t,c),"E" if t<=c else "C") for t,c in pairs]
        g=analyze(data,path)
        print("observed",data,"estimate",g["corrected_median"],"true lower C",sorted(c for t,c in pairs)[1])
    for data in [[(0,"C"),(100,"C")], [(1,"E"),(1,"E"),(1,"C"),(2,"E")],[(1,"E"),(1,"E")],[(1,"C"),(1,"C")]]:
        g=analyze(data,path)
        for row in g["rows"]:
            assert Fraction(row["event_survival"])*Fraction(row["corrected"])==Fraction(row["observed_tail"])
        print("data",data,"midpoint/corrected/flipped",g["observed_median_midpoint"],g["corrected_median"],g["flipped_median"],"last G",g["rows"][-1]["corrected"])
