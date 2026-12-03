"""Inspect how SWI's head-unification flag changes whether a clause reaches its cut."""
import argparse
import csv
import subprocess
import sys
from verify import ROOT, answers, run

parser = argparse.ArgumentParser()
parser.add_argument("--swipl", default="swipl")
args = parser.parse_args()
path = ROOT / "examples/trees.pl"
source = path.read_text()
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["query","project_answers","swi_occurs_true","swi_occurs_false","matches_finite"])
for goal in ["pick(T)","pick(box(X)),same(T,X)","item(bag(T))","link(a,T)",
             "same(pair(a,b),pair(T,b))","same(A,node(A)),same(T,ok)",
             "link(X,Y),link(Y,X),same(T,ok)","route(V,V,T)"]:
    actual = "[" + ",".join(row["T"] for row in answers(run(source, goal))) + "]"
    columns = []
    for flag in ["true","false"]:
        script = f"set_prolog_flag(occurs_check,{flag}),findall(T,({goal}),L),write_canonical(L),halt"
        result = subprocess.run([args.swipl,"-q","-f","none","-s",str(path),"-g",script],
                                capture_output=True, text=True, check=True, timeout=15)
        columns.append(result.stdout)
    writer.writerow([goal, actual, *columns, actual == columns[0]])
    if actual != columns[0]:
        raise RuntimeError(f"finite tree answer mismatch for {goal}")
