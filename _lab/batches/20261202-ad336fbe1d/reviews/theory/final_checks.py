"""Independent final checks. python -B final_checks.py p01 /path/to/repository"""
import argparse
import csv
import gzip
import io
import json
import platform
import random
import subprocess
import sys
import tempfile
from decimal import Decimal
from fractions import Fraction as F
from pathlib import Path

import challenge


def run(*args, data=None, ok=True):
    p = subprocess.run([sys.executable, "-B", *map(str, args)], cwd=project, input=data,
                       text=True, capture_output=True)
    if ok:
        assert p.returncode == 0, (args, p.stderr)
    return p


def parse_big(data):
    return json.loads(data, parse_int=lambda s: int(Decimal(s)))


def rows(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf8") as f:
        return list(csv.DictReader(f))


def repeat_table(replay, saved, ignore):
    a, b = rows(replay), rows(saved)
    assert len(a) == len(b)
    assert all({k: v for k, v in x.items() if k not in ignore} ==
               {k: v for k, v in y.items() if k not in ignore} for x, y in zip(a, b))
    return {"rows":len(a), "matched_columns":[k for k in a[0] if k not in ignore]}


def p01():
    raw = challenge.p01()
    f = tmp / "sensitivity.json"
    run("sensitivity.py", f)
    assert f.read_bytes() == (evidence/"sensitivity.json").read_bytes()
    saved = json.loads(f.read_bytes())
    oracle = {s["t"]:s for s in raw["sweep"]}
    for s in saved["internal"]["samples"]:
        t = F(s["t"])
        if t.denominator == 1:
            o = oracle[int(t)]
            assert (F(s["cost"]),s["root"],s["depth"],s["optimal_depths"]) == (
                    o["cost"],o["root"],o["gap_depth"],o["optimal_slopes"])
    huge = "9"*4300
    d = int(huge)
    a = parse_big(run("obst.py","-",data='{"keys":[0],"p":['+huge+'],"q":['+huge+',0]}').stdout)
    assert (a["weight"],a["weighted_comparisons"],a["dummy_visit_cost"],a["mean"]) == (2*d,2*d,3*d,"1")
    # Hold out two profiles and mirror their key/gap sequences.
    from sensitivity import envelope
    rng = random.Random(1905)
    tests = 0
    for n in (5,6):
        p = [rng.randrange(12) for _ in range(n)]
        q = [rng.randrange(12) for _ in range(n+1)]
        for gap in range(n+1):
            left=envelope(p,q,gap,7)
            right=envelope(p[::-1],q[::-1],n-gap,7)
            a={s["t"]:(s["cost"],s["optimal_depths"],s["optimal_shapes"]) for s in left["samples"]}
            b={s["t"]:(s["cost"],s["optimal_depths"],s["optimal_shapes"]) for s in right["samples"]}
            assert a==b
            tests += len(a)
    return dict(giant_integer="all three exact numeric fields and mean matched",original=raw["demo"],
                integer_oracle_points=len(oracle),envelope="byte-exact",
                segments=saved["internal"]["segments"], mirrored_samples=tests,
                extra_at_127=saved["hit_only_costs"][-1]["extra_comparisons"])


def p02():
    from ledger import Case, Grid
    from peak_phase import series
    import mpmath as mp
    raw = challenge.p02()
    for r in raw["polynomial"]:
        assert r["target"] is False and r["false_stop"] == (r["level"]==4)
        assert r["abs_error"] == float(F(r["mathematical_error"]))
    for format in ("csv","table"):
        result = run("ledger.py","--family","polynomial","--tol","1e-20","--format",format)
        if format=="csv":
            level4 = [r for r in csv.DictReader(io.StringIO(result.stdout)) if r["level"]=="4"]
            assert len(level4)==2 and all(r["target"]=="False" and r["false_stop"]=="True" for r in level4)
        else:
            assert sum("FALSE" in line and " no " in line for line in result.stdout.splitlines())>=2
    run("peak_phase.py","--outdir",tmp)
    run("study.py","--outdir",tmp)
    deterministic = ["phase-layers.csv","phase-summary.json","study.json","layers.csv"]
    assert all((tmp/p).read_bytes()==(evidence/p).read_bytes() for p in deterministic)
    mp.mp.dps=105
    def mp_value(q):
        return mp.mpf(q.numerator)/q.denominator
    rng = random.Random(331207)
    high=[]
    for _ in range(72):
        c = rng.uniform(0.0001,0.9999)
        w = 10**rng.uniform(-15,-0.1)
        case = Case("peak",center=c,width=w)
        ref = case.reference_bounds()
        cc,ww=mp_value(F(c)),mp_value(F(w))
        v=mp.atan(cc/ww)+mp.atan((1-cc)/ww)
        assert mp_value(ref.lower)<=v<=mp_value(ref.upper)
        high.append(float(ref.upper-ref.lower))
    held=[]
    for c,w in [(.173123425901,1e-12),(.81379623104,1e-10),(.5,1e-14),(.993129,1e-6)]:
        case=Case("peak",center=c,width=w)
        grid=Grid(levels=11,budget=4098,tol=1e-8)
        case_rows=[]
        for split in (False,True):
            trial=series(case,grid,split)
            assert trial[-1]["calls"]<=grid.budget
            if split:
                assert all(r["calls_left"]+r["calls_right"]==r["calls"] for r in trial)
            cc,ww=mp_value(F(c)),mp_value(F(w))
            expected=mp.atan(cc/ww)+mp.atan((1-cc)/ww)
            for row in trial:
                err=abs(expected-mp_value(F(row["estimate"])))
                assert mp_value(F(row["error_lower"]))<=err<=mp_value(F(row["error_upper"]))
                assert (err<=grid.tol)==row["target"]
            case_rows.append(dict(split=split,calls=trial[-1]["calls"],last_error=trial[-1]["abs_error"],
                                  first_target=next((r["calls"] for r in trial if r["target"]),None)))
        held.append(dict(c=c,w=w,runs=case_rows))
    return dict(original=raw["polynomial"],heldout=held,mpmath_version=mp.__version__,
                precision_digits=105,ref_checks=len(high),max_ref_width=max(high),
                regenerated_exactly=deterministic, phase_rows=len(rows(tmp/"phase-layers.csv")),
                main_rows=len(rows(tmp/"layers.csv")))


def p03():
    raw=challenge.p03()
    x="1"+"0"*2150
    data='{"a":[[0,0]],"b":[['+x+',0]],"threshold_sq":0}'
    root=parse_big(run("leash.py","--certificate",data=data).stdout)
    assert root["exact_sq"]==10**4300 and root["certificate"]["maximum_sq"]==10**4300
    a=[(0,0)]*256
    a[64]=(0,2)
    b=[(0,0)]*256
    hold=[]
    for a1,b1 in ((a,b),(b,a)):
        s=json.dumps(dict(a=a1,b=b1,threshold_sq=1))
        for flag in ([],["--full-scan"]):
            obj=json.loads(run("leash.py","--mode","decide",*flag,data=s).stdout)
            hold.append(obj)
    assert [h["visited_cells"] for h in hold]==[16640,65536,65536,65536]
    assert all(not h["reachable"] for h in hold)
    bench=run("bench_pruning.py")
    (tmp/"bench.csv").write_text(bench.stdout)
    matches=repeat_table(tmp/"bench.csv",evidence/"v3-pruning.csv",{"cpu_ns"})
    paired=run("summarize_pruning.py",data=(evidence/"v3-pruning.csv").read_text())
    assert paired.stdout == (evidence/"v3-paired.csv").read_text()
    for script,rawfile in [("check_greedy.py","v3-unique-trap.json"),("validate.py","v3-validation.json")]:
        assert json.loads(run(script).stdout)==json.loads((evidence/rawfile).read_text())
    return dict(giant_integer="4301 digits, exact square and certificate match",
                original_positive=raw["demo"],original_greedy_family=raw["greedy_exponential"],
                transpose=hold,paired_repeat=matches,paired_groups=len(rows(evidence/"v3-paired.csv")),
                deterministic=["v3-unique-trap.json","v3-validation.json","v3-paired.csv"])


def p04():
    from graph_io import graph_from_json
    from solve import solve
    from verify import check
    d="9"*4300
    graph='{"n":2,"edges":[{"id":"lo","u":0,"v":0,"w":-'+d+'},{"id":"hi","u":1,"v":1,"w":'+d+'}]}'
    f, cert = tmp/"graph.json",tmp/"certificate.json"
    f.write_text(graph)
    cert.write_text(run("solve.py",f).stdout)
    j = parse_big(cert.read_text())
    assert j["mean"]==[-int(d),1] and j["slack"]=={"lo":0,"hi":2*int(d)}
    assert parse_big(run("verify.py",f,cert).stdout)["valid"]
    q=json.loads(run("experiments/challenges.py").stdout)["wrong_length"]
    vs={int(k):F(v) for k,v in q["ratios"].items()}
    assert q["selected_maximizing_k"]==6 and q["maximizing_k"]==[k for k in vs if vs[k]==max(vs.values())]
    run("experiments/edge_order.py","--output",tmp/"ordering")
    run("experiments/study.py","--output",tmp/"study")
    skip={"value_ns","certificate_ns","verify_ns","baseline_ns"}
    order=repeat_table(tmp/"ordering/trials.csv",evidence/"edge-order/trials.csv",skip)
    small=repeat_table(tmp/"study/raw.csv.gz",evidence/"study/raw.csv.gz",skip)
    rng=random.Random(9016)
    test=[]
    for n in [11,19,43]:
        potential=[0]+[-rng.randrange(1,99) for _ in range(n-1)]
        edges=[]
        def edge(i,j,slack):
            edges.append(dict(id="e"+str(len(edges)),u=i,v=j,w=potential[j]-potential[i]+7+slack))
        for i in range(n-1):
            edge(i,i+1,0)
            if i%4!=3:
                edge(i+1,i,rng.choice([0,2,7]))
        edge(n-1,n-1,0)
        for i in range(n):
            for j in range(i+2,n):
                if rng.random()<.09:
                    edge(i,j,rng.randrange(15))
        rng.shuffle(edges)
        g=graph_from_json(dict(n=n,edges=edges))
        a,s=solve(g,"scc")
        b,t=solve(g,"global")
        assert a==b and a["potential"]==potential and a["mean"]==[7,1] and check(g,a)["valid"]
        test.append(dict(n=n,edges=len(edges),scc=s["scc_count"],scc_scans=s["bf_scans"],global_scans=t["bf_scans"]))
    # Edge identifiers are exchanged as JSON strings. Preserve bytes to detect
    # both error-exit and apparently successful non-UTF-8 emission.
    surrogates=[]
    for cp in [0xd800,0xdcff,0x1f642]:
        f.write_text(json.dumps(dict(n=1,edges=[dict(id=chr(cp),u=0,v=0,w=0)])))
        p=subprocess.run([sys.executable,"-B","solve.py",str(f)],cwd=project,capture_output=True)
        cert.write_bytes(p.stdout)
        try:
            decoded=p.stdout.decode("utf8")
            good_encoding=True
        except UnicodeError:
            decoded=""
            good_encoding=False
        v=subprocess.run([sys.executable,"-B","verify.py",str(f),str(cert)],cwd=project,capture_output=True)
        surrogates.append(dict(codepoint=hex(cp),solve_exit=p.returncode,utf8=good_encoding,
                               retained_id=bool(decoded) and json.loads(decoded).get("cycle")==[chr(cp)],
                               verify_exit=v.returncode,stderr=p.stderr.decode("utf8","replace").splitlines()[-1:]))
    return dict(large="verified separately; exact -D and 2D",maximizers=q["maximizing_k"],
                edge_order=order,small_graphs=small,known_potentials=test,id_exchange=surrogates)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slot",choices=("p01","p02","p03","p04"))
    parser.add_argument("root",type=Path)
    args=parser.parse_args()
    project,=args.root.resolve().glob("*--ad33--"+args.slot)
    evidence=project/"evidence"
    sys.path.insert(0,str(project))
    challenge.project=project
    with tempfile.TemporaryDirectory() as folder:
        tmp=Path(folder)
        result=globals()[args.slot]()
    print(json.dumps(dict(slot=args.slot,python=sys.version,platform=platform.platform(),
                          results=result),indent=2,ensure_ascii=True))
