"""极值、独立穷举与紧凑 CSV 复现。运行 python3 -B reproduce_cover.py。"""
import csv
import itertools
import json
from pathlib import Path
import os
import subprocess
import sys
import tempfile

from checker import verify
from engine import new, advance

BASE = Path(__file__).resolve().parent


def command(*args, expect=0):
    proc = subprocess.run([sys.executable,"-B",*map(str,args)], cwd=BASE, capture_output=True,text=True)
    if proc.returncode != expect:
        raise ValueError(f"{args}: {proc.returncode}, {proc.stderr}")
    return proc.stdout.strip() if expect == 0 else proc.stderr.strip()


def check_small():
    # 直接穷举每个函数的所有剩余类，含非平凡常值函数和普通树。
    total = covered = 0
    for p,e in [(2,1),(2,2),(2,3),(3,2),(5,2)]:
        m=p**e
        for coeff in itertools.product(range(-2,3), repeat=3):
            problem={"coefficients":list(coeff),"prime":p,"exponent":e}
            state=advance(new(problem,strategy="auto"),100)
            assert verify(state) == "complete"
            actual=sorted(a+i*d for a,d,n in state["families"] for i in range(n))
            values=[sum(a*r**i for i,a in enumerate(coeff)) % m for r in range(m)]
            assert actual == [r for r,v in enumerate(values) if v == 0]
            constant = len(set(values)) == 1
            assert (state["format"] == "lift-orchard/cover-1") == constant
            total += 1
            covered += constant
    return {"inputs":total,"constant_functions":covered,"tree_inputs":total-covered}


def exercise(directory):
    p,e=251,128
    modulus=p**e
    records=[]
    src, state, exported=directory/"input.json", directory/"state.json", directory/"family.csv"
    def save(c):
        src.write_text(json.dumps({"coefficients":c,"prime":p,"exponent":e}))
    save([0])
    command("orchard.py","solve",src,"--strategy","tree","--budget","380","-o",state)
    tree=json.loads(state.read_text())
    records.append({"case":"zero-tree","bytes":state.stat().st_size,"status":tree["status"],
                    "branches":len(tree["branches"]),"pending_nodes":sum(i[3] for i in tree["frontier"])})
    for label,c,count in [("zero",[0],modulus),("nonzero-multiple",[-2*modulus],modulus),
                          ("dies-at-target",[p**(e-1)],0)]:
        save(c)
        command("orchard.py","solve",src,"--budget","0","-o",state)
        command("checker.py",state,"--problem",src)
        command("orchard.py","resume",state,"--budget","1","-o",state)
        proof=json.loads(state.read_text())
        checked=command("checker.py",state,"--problem",src)
        bounds=json.loads(command("orchard.py","count",state))
        assert bounds["exact"] and bounds["lower"] == bounds["upper"] == count
        export_log=command("orchard.py","export",state,"--layout","families","-o",exported)
        with exported.open() as stream:
            rows=list(csv.DictReader(stream))
        restored=sum(int(row["count"]) for row in rows)
        assert restored == count
        records.append({"case":label,"bytes":state.stat().st_size,"checker":checked,"count":count,
                        "first_empty_level":proof["coverage"]["first_empty_level"],
                        "csv_rows":len(rows),"csv_count_after_reopen":restored,"export":export_log})
    # 改写同模数下的非零常数为“全域成立”，独立检查器须拒绝。
    proof["families"]=[[0,1,modulus]]
    proof["root_count"]=modulus
    state.write_text(json.dumps(proof))
    rejection=command("checker.py",state,"--problem",src,expect=2)
    return {"max_cases":records,"forged_death_to_full":rejection}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as temp:
        data=exercise(Path(temp))
    data["small_oracle"]=check_small()
    print(json.dumps(data,indent=2,ensure_ascii=False))
