"""Exact piecewise contact transitions of the uniform spike; compare normal CLI and oracle."""
from fractions import Fraction as F
from pathlib import Path
import json,sys,subprocess,tempfile
with tempfile.TemporaryDirectory() as tmp:
    src=Path(tmp)/"load.json"
    for q in map(F,["0","1/3","3334/10000","9999/10000","1","10001/10000"]):
        cfg=json.loads(Path("examples/spike.json").read_text())
        cfg["p"]=[str(q)]*3
        src.write_text(json.dumps(cfg))
        a=json.loads(subprocess.check_output([sys.executable,"-B","string_lab.py",src,"--oracle"]))
        if q<=F(1,3): u=[0,1,F(2,3)-q,F(1,3)-q,0]
        elif q<=1: u=[0,1,(1-q)/2,0,0]
        else: u=[0,1,0,0,0]
        expected=[str(v) for v in u]
        assert a["envelope"]["u"]==a["oracle"]["u"]==expected
        print(str(q),expected,a["envelope"]["r"],a["envelope"]["state"],a["clip"]["kkt"])
