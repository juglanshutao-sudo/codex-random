"""复验命令行闭环、数论基线和反例。JSON 结果输出到 stdout。"""
import argparse
import copy
import csv
import io
import itertools
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

from engine import advance, new
from checker import verify

BASE = Path(__file__).resolve().parent


def require(condition, label):
    if not condition:
        raise ValueError(label)


def spec(c, p, e):
    return {"coefficients": list(c), "prime": p, "exponent": e}


def roots(state):
    return sorted(a+i*s for a,s,n in state["families"] for i in range(n))


def grid():
    counts = []
    for p, e in itertools.product([2,3,5], range(1,5)):
        root_count = 0
        for coeff in itertools.product([-1,0,1], repeat=3):
            state = advance(new(spec(coeff,p,e)), 10000)
            require(verify(state) == "complete", "网格没有完成")
            direct = [r for r in range(p**e)
                      if sum(a*r**i for i,a in enumerate(coeff)) % p**e == 0]
            require(roots(state) == direct, str((coeff,p,e)))
            root_count += len(direct)
        counts.append({"p":p, "e":e, "cases":27, "roots_compared":root_count})
    return counts


def prefix_check():
    counts = []
    for c,p,e in [((0,),3,3), ((9,),3,3), ((-7,0,1),3,4), ((0,0,1),2,4),
                  ((1,0,1),3,2), ((0,-1,0,1),5,3)]:
        full = advance(new(spec(c,p,e)), 10000)
        steps = p+len(full["branches"])
        for cut in range(steps+1):
            part = advance(new(spec(c,p,e)), cut)
            verify(part)
            clone = json.loads(json.dumps(part))
            require(advance(clone, steps-cut) == full, "恢复结果不符")
        counts.append({"input":spec(c,p,e), "cuts_verified":steps+1})
    return counts


def cli_flow():
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as folder:
        directory = Path(folder)
        cert, saved, out = (directory/name for name in ("work.json","direct.json","roots.csv"))
        rows = []
        def run(script, args, expected=0):
            proc = subprocess.run([sys.executable, "-B", str(BASE/script), *args], cwd=directory,
                                  capture_output=True, text=True)
            require(proc.returncode == expected, proc.stderr + proc.stdout)
            rows.append({"args":[str(x).replace(str(directory)+"/","").replace(str(BASE)+"/","")
                                 for x in [script, *args]],
                         "exit":proc.returncode, "stdout":proc.stdout.strip(), "stderr":proc.stderr.strip()})
        src = BASE/"examples"/"singular.json"
        run("orchard.py", ["solve",src,"-o",cert,"--budget","4"])
        run("orchard.py", ["export",cert,"-o",out],2)
        require(not out.exists(),"部分导出产生输出")
        run("checker.py", [cert,"--problem",src])
        run("orchard.py", ["resume",cert,"-o",cert,"--budget","3"])
        run("orchard.py", ["solve",src,"-o",saved])
        require(cert.read_bytes() == saved.read_bytes(), "续跑证书字节不符")
        run("orchard.py", ["inspect",cert])
        run("orchard.py", ["export",cert,"-o",out])
        restored = sorted(int(row["residue"]) for row in csv.DictReader(io.StringIO(out.read_text())))
        require(restored == [0,4,8,12],"重新打开 CSV 不符")
        source = json.loads(cert.read_text())
        attacks = []
        def attack(name, edit):
            fake = copy.deepcopy(source)
            edit(fake)
            cert.write_text(json.dumps(fake))
            run("checker.py",[cert,"--problem",src],2)
            attacks.append({"case":name, "error":rows[-1]["stderr"]})
        attack("删除中间的消亡见证", lambda obj: obj["branches"].pop(2))
        attack("将奇异分裂删成消亡", lambda obj: obj["branches"][0].update(kind="dead"))
        attack("重复末端根族", lambda obj: obj["families"].append(obj["families"][0]))
        attack("删去分裂子根", lambda obj: obj["families"][0].__setitem__(2,1))
        attack("将根族中的 0 改作 false",lambda obj: obj["families"][0].__setitem__(0,False))
        invalid = directory/"bad-input.json"
        invalid.write_text(json.dumps(spec([0,1],4,2)))
        run("orchard.py", ["solve",invalid,"-o",saved],2)
        return {"runs":rows,"restored_csv":restored, "attacks":attacks,"direct_equals_resumed_bytes":True}


def external():
    import sympy
    from sympy.ntheory import polynomial_congruence
    x = sympy.Symbol("x")
    rows = []
    for c,p,e in [((0,0,1),2,4),((-7,0,1),3,5),((7,0,1),2,8),((1,0,1),3,1),
                  ((0,-1,0,1),5,3),((-3,0,3),3,4)]:
        f = sum(a*x**i for i,a in enumerate(c))
        baseline = sorted(map(int, polynomial_congruence(f,p**e)))
        actual = advance(new(spec(c,p,e)),10000)
        require(roots(actual) == baseline,"外部参照不符")
        rows.append({"polynomial":str(f), "modulus":p**e, "roots":baseline})
    return {"sympy":sympy.__version__, "cases":rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sympy",action="store_true",help="另做六组 SymPy 对照，需要安装 SymPy")
    args = parser.parse_args()
    result = {"python":platform.python_version(),"grid":grid(),"prefixes":prefix_check(),"cli":cli_flow()}
    if args.sympy:
        result["external"] = external()
    print(json.dumps(result,ensure_ascii=False,indent=2))
