"""Record the published CLI receiving actions via stdin; the script contains spoilers."""
from pathlib import Path
import subprocess
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from court import Hearing,claim_id
from test_court import certificates
g=Hearing(7)
steps=[]
for stage in (1,2,3):
    i,chains=next(certificates(g.case))
    for j in range(4):steps.append(f"ask W{j+1}")
    for j in range(len(g.case["records"])):steps.append(f"read R{j+1}")
    steps.append("file "+claim_id(i)+" "+" ".join(f"R{x+1}" for x in chains[0]))
    steps.append("next")
    if stage<3:g.stage+=1;g.open_case()
data="\n".join(steps)+"\n"
out=root/"evidence"
(out/"demo-input.txt").write_text(data)
r=subprocess.run([sys.executable,"-B",str(root/"court.py"),"--seed","7"],input=data,
                 text=True,capture_output=True,check=True)
(out/"transcript.txt").write_text(r.stdout)
