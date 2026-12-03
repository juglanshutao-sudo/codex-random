"""Reproduce the raw finite-tree and external SWI answer tables."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from horn import program, query
from solver import walk

def solve(source, goal):
    goals, variables = query(goal)
    events = list(walk(program(source), goals, variables))
    assert events[-1]["status"] == "exhausted"
    return [e["binding"] for e in events if e["kind"] == "answer"]

def pairs(seq):
    return "|".join(f"{a}>{b}" for a, b in seq)

def finite(writer):
    # One deterministic search tree: two ordered edges, or one ordered edge.
    # The independent oracle expands those possibilities directly, including duplicates.
    options = [("a","b"),("b","a"),("b","c"),("c","c"),("a","b"),("d","a")]
    writer.writerow(["mask","input_edges","tree_answers","interpreter_answers","agree"])
    for mask in range(1 << len(options)):
        edges = [("u","v")] + [e for i,e in enumerate(options) if mask & (1 << i)]
        source = "\n".join(f"arc({a},{b})." for a,b in edges)
        source += "\nlink(X,Y) :- arc(X,Z), arc(Z,Y).\nlink(X,Y) :- arc(X,Y)."
        expected = [(a,b) for a,z in edges for k,b in edges if z == k] + edges
        actual = [(r["A"],r["B"]) for r in solve(source, "link(A,B)")]
        writer.writerow([mask, pairs(edges), pairs(expected), pairs(actual), expected == actual])
        if expected != actual:
            raise RuntimeError(f"case {mask} differs")

def external(writer, executable):
    cases = [("after","pick(X)"),("before","pick(X)"),("none","pick(X)"),("failure","pick(X)"),
             ("recursive","path(a,X)"),("none","pick(X),!"),("after","pick(X),color(X)")]
    version = subprocess.check_output([executable, "--version"], text=True).strip()
    writer.writerow(["engine","fixture","query","swi_answers","interpreter_answers","agree"])
    for name, goal in cases:
        path = ROOT / "examples" / (name + ".pl")
        driver = f"findall(X,({goal}),Xs),atomic_list_concat(Xs,'|',A),writeln(A),halt"
        result = subprocess.run([executable, "-q", "-f", "none", "-s", str(path), "-g", driver],
                                capture_output=True, text=True, check=True, timeout=15)
        output = result.stdout.rstrip("\n")
        expected = output.split("|") if output else []
        actual = [r["X"] for r in solve(path.read_text(), goal)]
        writer.writerow([version, name, goal, json.dumps(expected), json.dumps(actual), expected == actual])
        if expected != actual:
            raise RuntimeError(f"{name} differs")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("oracle", choices=["tree","swi"])
    ap.add_argument("--swipl", default="swipl")
    args = ap.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    if args.oracle == "swi":
        external(writer, args.swipl)
    else:
        finite(writer)
