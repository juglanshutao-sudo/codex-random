"""Independent review. Argument is the frozen source directory. No source-tree writes."""
import csv
import json
import math
import pathlib
import statistics
import subprocess
import sys
import tempfile
from fractions import Fraction

root = pathlib.Path(sys.argv[1]).resolve()
rows = [(2,5,4,47),(3,2,3,66),(7,6,5,11),(3,1,2,24)]
cases = {
    "independent_four_rows": rows,
    "fixed_full_and_retained_totals": [(2,4,5,7),(5,3,3,7),(7,2,2,7),(4,4,3,7)],
    "proportional": [(i,3*i,i*i+1,1) for i in range(1,9)],
    "constant_component": [(2,i,10-i,1) for i in range(1,8)],
}
with tempfile.TemporaryDirectory() as temp:
    for label, table in cases.items():
        path = pathlib.Path(temp)/"table.csv"
        with path.open("w") as f:
            writer = csv.writer(f)
            writer.writerow(["sample","a","b","c","d"])
            for row_number, row in enumerate(table, 1):
                writer.writerow([row_number,*row])
        factors = [str(i+1) for i in range(len(table))]
        cmd = [sys.executable,str(root/"closure.py"),str(path),"--pair","a","b","--keep","a","b","c","--scales",*factors]
        data = json.loads(subprocess.check_output(cmd))
        proportional = all(a * table[0][1] == b * table[0][0] for a,b,*_ in table)
        logvar = statistics.variance([math.log(a)-math.log(b) for a,b,*_ in table])
        rec = {"case":label,"input":table,"exact_proportional":proportional,"logdiff_reference":logvar,"raw_vlr_reported":data["raw_log_difference_vlr"],"views":[]}
        for width, v in zip((4,3),data["views"]):
            xy = [(Fraction(r[0],sum(r[:width])),Fraction(r[1],sum(r[:width]))) for r in table]
            x,y = zip(*xy)
            corr = None if len(set(x))==1 or len(set(y))==1 else statistics.correlation(x,y)
            expected_var = 0 if proportional else logvar
            rec["views"].append({"width":width,"pearson_reference":corr,"pearson":v["pearson"],"vlr":v["vlr"],"scaled_vlr":v["scaled_vlr"],"strict_zero":v["vlr"] == expected_var if proportional else None})
            assert abs(v["vlr"]-expected_var)<1e-12
            assert abs(v["scaled_vlr"]-expected_var)<1e-12
            if corr is None:
                assert v["pearson"]["value"] is None
            else:
                assert abs(v["pearson"]["value"]-corr)<1e-12
                assert abs(v["scaled_pearson"]["value"]-corr)<1e-12
        print(json.dumps(rec))
    for cmd, expected in [(["probe.py",temp], "evidence/v0"),(["verify.py"],None)]:
        out=subprocess.check_output([sys.executable,*cmd],cwd=root,text=True)
        if expected:
            eq={f.name:f.read_bytes()==(root/expected/f.name).read_bytes() for f in pathlib.Path(temp).glob("*.csv") if f.name != "table.csv"}
            print("replay",cmd[0],out.strip(),eq)
            assert all(eq.values())
        else:
            assert json.loads(out)==json.loads((root/"evidence/v1-checks.json").read_text())
            print("replay",cmd[0],"matching saved checks:",len(json.loads(out)))
