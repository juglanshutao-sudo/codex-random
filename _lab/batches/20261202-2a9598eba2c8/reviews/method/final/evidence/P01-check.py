"""Metamorphic and analytical envelope checks; execute from project directory."""
from fractions import Fraction as F
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

with TemporaryDirectory() as tmp:
    case=Path(tmp)/"case.json"
    data=json.loads(Path("examples/reversal.json").read_text())
    data.update(odds_ratio="1",light="1/6",heavy="5/6")
    for lo,hi,expected in [("1/6","5/6",F(1,8)),("5/6","1/6",F(7,8)),("1/2","1/2",F(0))]:
        data.update(light=lo,heavy=hi);case.write_text(json.dumps(data))
        cmd=[sys.executable,"loadmix.py","envelope",str(case),"--old-range","1/4","3/4","--new-range","1/2","1"]
        report=json.loads(subprocess.check_output(cmd))
        # At OR=1, the sign follows v-u. The negative triangle is 1/8 of the input rectangle.
        law={k:F(v) for k,v in report["direction_share"].items()}
        assert law["lower"]==expected and law["tie"]==(lo==hi) and sum(law.values())==1
        print(lo,hi,law)
