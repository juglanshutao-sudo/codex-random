"""Run the public CLI and test known equilibria, exact certificates and input errors."""
import csv
import json
from fractions import Fraction as Q
from pathlib import Path
from io import StringIO
import subprocess
import sys
from tempfile import TemporaryDirectory

from string_lab import Case, enumerate_sets, solve

HERE = Path(__file__).resolve().parent

def command(path, *args):
    return subprocess.run([sys.executable,"-B",str(HERE/"string_lab.py"),str(path),*args],capture_output=True,text=True)

def main():
    with TemporaryDirectory() as temp:
        path = Path(temp)/"input.json"
        base = json.loads((HERE/"examples/spike.json").read_text())
        valid = command(HERE/"examples/spike.json","--oracle")
        valid.check_returncode()
        s = json.loads(valid.stdout)
        assert s["envelope"]["u"]==s["oracle"]["u"]==["0","1","2/3","1/3","0"]
        assert s["envelope"]["r"]==s["oracle"]["r"]==["4/3","0","0"] and s["clip"]["r"]==["2","-1","0"]
        assert s["envelope"]["energy"]=="2/3" and s["clip"]["energy"]=="1"
        c = Case.parse(json.loads((HERE/"examples/heterogeneous.json").read_text()))
        x = solve(c)["envelope"]
        o = enumerate_sets(c)
        assert x["u"]==o["u"] and x["r"]==o["r"] and x["kkt"]
        for index in range(1,9):
            c = Case.parse(dict(k=[2]*(index+1),h=[-3]*index,p=[0]*index,ends=[-1,1]))
            a = solve(c)["envelope"]
            assert a["u"]==[Q(-1)+Q(2*i,index+1) for i in range(index+2)]==enumerate_sets(c)["u"]
            assert a["state"]==["clear"]*index
        c = Case.parse(dict(ends=[2,-1],k=[2,4],p=[1],h=[-10]))
        assert solve(c)["free"]==[2,Q(-1,6),-1]
        for patch in ({"k":[1,0,1,1]}, {"p":[0,-1,0]}, {"h":[1]}, {"ends":[1]},
                      {"p":[0,True,0]}, {"h":["1/0",0,0]}, {"p":[0.5,1,0]}, {"unexpected":[]}, {"h":None}):
            path.write_text(json.dumps(base|patch))
            assert command(path).returncode==2,patch
        for raw in ("invalid", "[]", "{}"):
            path.write_text(raw)
            assert command(path).returncode==2
        assert command(Path(temp)/"missing.json").returncode==2
        path.write_text(json.dumps(dict(ends=[0,0],k=[1]*10,h=[0]*9,p=[0]*9)))
        assert command(path).returncode==0 and command(path,"--oracle").returncode==2
        phases = subprocess.run([sys.executable,"-B",str(HERE/"transitions.py")],capture_output=True,text=True,check=True)
        rows=list(csv.DictReader(StringIO(phases.stdout)))
        touches=[(r["probe"],r["load"],r["state"]) for r in rows if r["probe"].startswith("touch")]
        assert touches==[("touch_3","1/3","bearing clear touch"),("touch_2","1","bearing touch bearing"),
                         ("touch_3","2/5","bearing clear touch"),("touch_2","4","bearing touch bearing")]
        for bad in ("0","-1","bad"):
            invalid=subprocess.run([sys.executable,"-B",str(HERE/"transitions.py"),"--k","1",bad,"1","1"],capture_output=True)
            assert invalid.returncode==2 and not invalid.stdout
        subprocess.run([sys.executable,"-B",str(HERE/"refinement.py"),temp],check=True)
        with (Path(temp)/"mesh_metrics.csv").open() as f:
            for row in csv.DictReader(f):
                n=int(row["N"])
                assert row["kkt"]=="True"
                if n%4==0:
                    assert Q(row["nodal_max_error"])==0 and Q(row["sum_reaction"])==Q(1,2)
                    assert Q(row["profile_max_error"])==Q(1,8*n*n)
                else:
                    assert Q(row["support_error"])==Q(1,4*n) and Q(row["nodal_max_error"])==Q(1,32*n*n)
    print("PASS: spike, heterogeneity, unequal ends, 1–8 interior nodes, energies, labels, malformed inputs, oracle limit, both phase transitions and eight mesh refinements.")

if __name__=="__main__":
    main()
