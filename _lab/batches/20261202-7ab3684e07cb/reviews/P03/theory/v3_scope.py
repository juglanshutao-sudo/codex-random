"""For the 3x3 identity margins, enumerate all permutations exactly; compare breakpoints."""
from fractions import Fraction as F
import itertools, json, subprocess, sys
from pathlib import Path
from tempfile import TemporaryDirectory
C=[[0,2,5],[3,0,4],[1,2,0]]
perms=list(itertools.permutations(range(3)))
with TemporaryDirectory() as temp:
    file=Path(temp)/"case.json";file.write_text(json.dumps(dict(costs=C,supply=[1]*3,demand=[1]*3)))
    for fee in map(F,["0","7/3","5","27/5","7","37/2"]):
        vals=[sum(C[i][p[i]] for i in range(3))+fee*(p[0]==0) for p in perms]
        best=min(vals)
        proc=subprocess.run([sys.executable,"-B","tariffs.py",str(file),"--cell","0","0","--at",str(fee)],capture_output=True,check=True)
        q=json.loads(proc.stdout)["query"]
        assert F(q["optimum_cost"])==best and q["equal_best_tables"]==vals.count(best)
        print("fee",fee,"min",best,"ties",vals.count(best))
