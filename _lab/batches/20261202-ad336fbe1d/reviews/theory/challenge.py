"""Independent review. Usage: python -B challenge.py PROJECT SNAPSHOT_ROOT.
Each invocation is a separate interpreter; it never writes to the source tree.
"""
import argparse
import json
import platform
import subprocess
import sys
import tempfile
from fractions import Fraction
from functools import lru_cache
from math import isqrt
from pathlib import Path


def command(*args, content=None):
    proc = subprocess.run([sys.executable, "-B", *args], cwd=project, input=content,
                          text=True, capture_output=True)
    return {"cmd": list(args), "code": proc.returncode, "stdout": proc.stdout,
            "stderr": proc.stderr}


def large_summary(run):
    return {"cmd": run["cmd"], "code": run["code"], "stdout_chars": len(run["stdout"]),
            "traceback": "Traceback" in run["stderr"], "last_stderr": run["stderr"].splitlines()[-1:]}


def p01():
    from obst import solve
    demo = command("obst.py", "examples/left-gap.json")
    sample = json.loads(demo["stdout"])
    test = command("-m", "unittest", "-v", "test_obst")
    p = [1, 6, 8, 0, 3, 5, 3]
    q = [3, 8, 7, 2, 6, 3, 7, 4]
    gap = 3
    # Each shape has one target depth per in-order alternating gap and key.
    @lru_cache(None)
    def profiles(size):
        if size == 0:
            return [((0,), -1)]
        return [(tuple(v+1 for v in left) + (1,) + tuple(v+1 for v in right), root)
                for root in range(size) for left, _ in profiles(root)
                for right, _ in profiles(size-root-1)]
    weights = [v for pair in zip(q, p) for v in pair] + [q[-1]]
    lines = [(sum(w*d for w, d in zip(weights, ds)), ds[2*gap], root)
             for ds, root in profiles(len(p))]
    rows = []
    for t in range(41):
        qq = q[:]
        qq[gap] += t
        result = solve({"keys": list(range(len(p))), "p": p, "q": qq})
        depth = next(x["comparisons"] for x in result["tree"]["nodes"] if x["id"] == f"gap:{gap}")
        cost, root = min((b+t*d, root) for b, d, root in lines)
        assert (cost, root) == (result["weighted_comparisons"], result["roots_by_start"][0][-1])
        rows.append(dict(t=t, cost=cost, root=root, gap_depth=depth,
                         optimal_slopes=sorted({d for b,d,_ in lines if b+t*d == cost})))
    d = "9"*4300
    big = command("obst.py", "-", content='{"keys":[0],"p":['+d+'],"q":['+d+',0]}')
    return dict(tests=test, demo={"cost":sample["tree_cost"], "mean":sample["mean"],
                "candidates":sample["candidates"]}, invalid=command("obst.py","examples/invalid.json"),
                inputs=dict(p=p,q=q,gap=gap), shapes=len(lines), sweep=rows,
                bounded_inputs_growing_output=large_summary(big))


def p02():
    from ledger import Case, Grid, experiment
    test = command("-m","unittest","-v","test_ledger")
    sample = command("ledger.py","--family","polynomial","--tol","1e-20","--format","json")
    small = json.loads(sample["stdout"])
    exact = Fraction(1,6)
    interesting = []
    for row in small["rows"]:
        if row["level"] in (3,4):
            actual = abs(exact-Fraction(row["estimate"]))
            interesting.append({k:row[k] for k in ("method","level","estimate","target","abs_error","delta_stop","false_stop")} |
                               {"mathematical_error":str(actual),"decimal_error": float(actual)})
    # Reuse the real CLI budget and compare its intended positive control.
    default = experiment(Case(alpha=0.5),Grid(levels=7))
    gain = [{"method":r["method"], "nodes":r["nodes"], "calls":r["calls"],
             "abs_error":r["abs_error"], "saturated":r["rounded"]} for r in default["rows"] if r["nodes"]==513]
    return dict(tests=test, friendly_error=command("ledger.py","--alpha","1"), polynomial=interesting,
                expected_reference="1/6",budget_513=gain)


def p03():
    from frechet import decide, exact, greedy, describe
    test = command("-m","unittest","-v")
    sample = json.loads(command("leash.py","--certificate","examples/trap.json")["stdout"])
    n = 256
    a = [(0,0)]*64 + [(0,2)] + [(0,0)]*(n-65)
    b = [(0,0)]*n
    flips = {direction: {"optimum_sq":exact(x,y),"decision":decide(x,y,1)}
             for direction,x,y in [("AB",a,b),("BA",b,a)]}
    family = []
    for n in (4,6,8,12,16):
        # Section 4.2 of Bringmann & Mulzer. Multiply the coordinates
        # of the alpha=3/2 construction by 2**n to make every coordinate integral.
        a = [((-3)**i * 2**(n-i),0) for i in range(1,n+1)]
        b = a[2:]
        opt = exact(a,b)
        g = describe(a,b,greedy(a,b))["maximum_sq"]
        ratio = Fraction(isqrt(g), isqrt(opt))
        family.append(dict(n=n,exact_sq=opt,greedy_sq=g,length_ratio=str(ratio),
                           predicted=str(Fraction(3,2)**(n-3))))
        assert ratio == Fraction(3,2)**(n-3)
    d = "1"+"0"*2150
    big = command("leash.py",content='{"a":[[0,0]],"b":[['+d+',0]],"threshold_sq":0}')
    return dict(tests=test, demo=dict(opt=sample["exact_sq"],greedy=sample["greedy"]["maximum_sq"]),
                invalid=command("leash.py","examples/invalid.json"),transpose=flips,
                greedy_exponential=family,bounded_inputs_growing_output=large_summary(big))


def p04():
    from graph_io import graph_from_json
    from solve import solve
    from verify import check
    demo = json.loads(command("solve.py","examples/multigraph.json")["stdout"])
    test = command("-m","unittest","discover","-s","tests","-v")
    rows = []
    for n in (8,32,128):
        chain = [dict(id="edge"+str(i),u=i,v=i+1,w=-1) for i in range(n-1)]
        loop = dict(id="stay",u=n-1,v=n-1,w=0)
        for order in ("forward","reverse"):
            edges = chain if order == "forward" else chain[::-1]
            g = graph_from_json(dict(n=n,edges=[loop,*edges]))
            cert, stats = solve(g)
            verified = check(g,cert)
            assert cert["potential"] == list(range(0,-n,-1))
            assert verified["mean"] == [0,1]
            rows.append(dict(n=n,edges=len(g.edges),order=order,mean=cert["mean"],cycle=cert["cycle"],
                             bf_scans=stats["bf_scans"],dp_scans=stats["dp_scans"],verified=verified["valid"]))
    d = "9"*4300
    graph = '{"n":2,"edges":[{"id":"lo","u":0,"v":0,"w":-'+d+'},{"id":"hi","u":1,"v":1,"w":'+d+'}]}'
    with tempfile.NamedTemporaryFile("w") as source:
        source.write(graph)
        source.flush()
        big = command("solve.py",source.name)
    issue = json.loads(command("experiments/challenges.py")["stdout"])["wrong_length"]
    return dict(tests=test, demo=dict(cycle=demo["cycle"],mean=demo["mean"]),
                invalid=command("solve.py","examples/invalid.json"),fixed_v_ratio_record=issue,
                order_effect=rows,bounded_inputs_growing_output=large_summary(big))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",choices=["p01","p02","p03","p04"])
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    project, = args.root.resolve().glob("*--ad33--"+args.project)
    sys.path.insert(0,str(project))
    result = globals()[args.project]()
    print(json.dumps(dict(project=project.name,python=sys.version,platform=platform.platform(),
                          results=result),ensure_ascii=False,indent=2))
