"""Independent checks against an immutable Git tree, using only the standard library."""
import argparse
import csv
import gzip
import itertools
import json
import math
import statistics
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from fractions import Fraction as Q
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
SLUGS = ["bragg-breadth", "pps-circuit", "dilation-period", "agreement-margins"]


def cli(project, *args, input_data=None, check=True):
    return subprocess.run([sys.executable, "-B", *map(str, args)], cwd=project,
                          text=True, input=input_data, capture_output=True, check=check)


def equal_files(src, dest):
    files = sorted(p.name for p in src.iterdir() if p.is_file())
    assert files == sorted(p.name for p in dest.iterdir() if p.is_file())
    for name in files:
        assert (src / name).read_bytes() == (dest / name).read_bytes(), name
    print("byte-identical outputs:", ", ".join(files))


def p01(project, scratch):
    ref = project / "evidence/study"
    cli(project, "experiment.py", "study", "--out", scratch)
    equal_files(ref, scratch)
    cfg = json.loads((ref / "config.json").read_text())
    with (ref / "draws.csv").open() as f:
        draws = defaultdict(list)
        for r in csv.DictReader(f):
            draws[int(r["trial"])].append((float(r["sample_z"]), float(r["standard_z"])))
    paired = defaultdict(dict)
    count = 0
    with gzip.open(ref / "trials.csv.gz", "rt") as f:
        for r in csv.DictReader(f):
            span, strain, bias = map(float, (r["span_deg"], r["strain_ue"], r["bias_mrad"]))
            trial, method = int(r["trial"]), r["method"]
            xy = []
            for i, (u,v) in enumerate(draws[trial]):
                theta = math.radians((70 + span*(i-2.5)/5)/2)
                x, c = math.sin(theta), math.cos(theta)
                k = cfg["wavelength_nm"]*cfg["shape_factor"]
                width = k/(cfg["size_nm"]*c) + 4*strain*1e-6*math.tan(theta)
                width += u * cfg["sample_noise_mrad"] / 1000
                if method == "uncorrected":
                    width += (0.70+0.25*math.tan(theta))/1000
                else:
                    width -= (v * cfg["standard_noise_mrad"] + bias)/1000
                xy.append((x, c*width))
            required = xy[:1] if method == "single" else xy
            if any(y <= 0 for x,y in required):
                assert r["reason"] == "nonpositive_width" and not r["slope_rad"]
                count += 1
                continue
            if method == "single":
                slope, intercept = 0, xy[0][1]
            else:
                # Pairwise differences solve OLS without using project centering code.
                pairs = list(itertools.combinations(xy, 2))
                slope = sum((x-u)*(y-v) for (x,y),(u,v) in pairs)/sum((x-u)**2 for (x,y),(u,v) in pairs)
                intercept = statistics.mean(y-slope*x for x,y in xy)
            expected_reason = "nonpositive_intercept" if intercept <= 0 else "negative_strain" if slope*250000 < -1e-6 else "ok"
            assert r["reason"] == expected_reason
            assert math.isclose(float(r["intercept_rad"]), intercept, abs_tol=2e-17)
            assert math.isclose(float(r["slope_rad"]), slope, abs_tol=2e-17)
            if method == "corrected" and strain == 400 and span in (20,100) and expected_reason == "ok":
                paired[bias,span][trial] = (abs(k/intercept-cfg["size_nm"]), abs(slope*250000-strain))
            count += 1
    print("independently checked fits", count)
    for bias in cfg["bias_mrad"]:
        left, right = paired[bias,20], paired[bias,100]
        overlap = left.keys() & right.keys()
        medians = [[round(statistics.median(src[t][j] for t in overlap), 3) for j in (0,1)] for src in [left,right]]
        print("bias, narrow/wide/both valid, matched medians", bias,len(left),len(right),len(overlap),medians)
    cfg["sample_noise_mrad"] = 20
    data = json.loads(cli(project, "experiment.py", "--config", "/dev/stdin", "replay", "--trial", 0,
                          input_data=json.dumps(cfg)).stdout)
    print("high-noise observed <=0", sum(p["sample_rad"]<=0 for p in data["peaks"]),
          {m:o["reason"] for m,o in data["fits"].items()})


def p02(project, scratch):
    cli(project, "experiment.py", "--out", scratch)
    equal_files(project / "output", scratch)
    report = scratch / "selected.json"
    cli_summary = cli(project, "pps.py", "--all", "--start", "3/2", "--json", report).stdout
    print(cli_summary.strip())
    values = [2,15,3,14,11,9]
    frames = {"main": ([1,2,3,2,1,3],values),"equal":([1]*6,values),
              "proportional":([1,2,3,2,1,3],[2,4,6,4,2,6])}
    count = 0
    for name, (sizes, vals) in frames.items():
        raw = {tuple(r["order"]): r for r in map(json.loads,(scratch/f"{name}.jsonl").read_text().splitlines())}
        if name == "main":
            common = set.intersection(*(set(map(tuple,r["zero_pairs"])) for r in raw.values()))
            mean_v = sum(Q(r["variance"]) for r in raw.values())/len(raw)
            assert not common and mean_v == Q(4004,15)
            print("uniform shuffled design: blind pairs, variance",len(common),mean_v)
        for order in itertools.permutations(range(6)):
            # Evaluate starts centered on every cell of a grid of spacing 1/3.
            total = sum(sizes)
            layout = list(itertools.chain.from_iterable([i]*sizes[i] for i in order))
            counter = Counter(tuple(sorted(layout[((2*s+1+2*j*total)//6)] for j in range(3))) for s in range(total))
            masses = {s:Q(c,total) for s,c in counter.items()}
            blind = [(chr(65+i),chr(65+j)) for i,j in itertools.combinations(range(6),2)
                     if all(i not in s or j not in s for s in masses)]
            variance = sum(prob*(sum(Q(vals[i]*total,3*sizes[i]) for i in s)-sum(vals))**2
                           for s,prob in masses.items())
            idx = order.index(0)
            encoded = tuple(chr(65+i) for i in order[idx:]+order[:idx])
            assert Q(raw[encoded]["variance"]) == variance
            assert [tuple(p) for p in raw[encoded]["zero_pairs"]] == blind
            count += 1
    print("independent complete linear order checks", count)
    invalid = cli(project,"pps.py","--start","1/0",check=False)
    print("start 1/0 exit, traceback", invalid.returncode, "Traceback" in invalid.stderr)


def point_count(pts, t):
    d = math.lcm(*(z.denominator for p in pts for z in p))
    pts = [(int(t*x*d), int(t*y*d)) for x,y in pts]
    def cross(p, q, z):
        return (q[0]-p[0])*(z[1]-p[1])-(q[1]-p[1])*(z[0]-p[0])
    xs, ys = zip(*pts)
    closed = inside = 0
    for x in range(min(xs)//d,max(xs)//d+1):
        for y in range(min(ys)//d,max(ys)//d+1):
            s = [cross(p,q,(x*d,y*d)) for p,q in zip(pts,pts[1:]+pts[:1])]
            if min(s)>=0 or max(s)<=0:
                closed += 1
                inside += 0 not in s
    return closed, inside


def p03(project, scratch):
    result = cli(project,"study.py","survey",scratch)
    print(result.stdout.strip())
    for name in ("cases.jsonl","counts.csv"):
        assert (scratch/name).read_bytes() == (project/"evidence"/name).read_bytes()
    extra = [["0","1/3"],["2","1/3"],["1","5/6"]]
    aug = json.loads(cli(project,"study.py","inspect","--file","/dev/stdin",input_data=json.dumps(extra)).stdout)
    print("out-of-survey partial control", aug["denominator"],aug["period"],aug["coef_periods"])
    assert (aug["denominator"],aug["period"]) == (6,3)
    records = [json.loads(line) for line in (scratch/"cases.jsonl").read_text().splitlines()]
    cases = [r for r in records if r["grid"]==6 and r["case"] in ("reference","Cx-","Cx+","control")]+[aug]
    for r in cases:
        pts = [tuple(map(Q,pt)) for pt in r["points"]]
        d = r["denominator"]
        for t in range(5*d,6*d):
            n, interior = point_count(pts,t)
            a,b,c = map(Q,r["polynomials"][t%d])
            assert n == a*t*t+b*t+c
            a,b,c = map(Q,r["polynomials"][-t%d])
            assert interior == a*t*t-b*t+c
    print("independent new (triangle,t) checks",sum(r["denominator"] for r in cases))
    data='[[0,0],[1,0],[0,Infinity]]'
    res=cli(project,"study.py","inspect","--file","/dev/stdin",input_data=data,check=False)
    print("nonfinite input exit, traceback",res.returncode,"Traceback" in res.stderr)


def oracle(cells):
    a,b,c,d=cells
    n=sum(cells)
    # Count differing label pairs directly; 1 - observed disagreement / chance disagreement.
    mismatch=(a+b)*(b+d)+(c+d)*(a+c)
    pooled_positive = 2*a+b+c
    pooled_negative = 2*d+b+c
    ac_denominator = pooled_positive**2+pooled_negative**2
    u = 1-Q((b+c)*n,mismatch) if mismatch else None
    v = 1-Q(4*n*(b+c),ac_denominator)
    return u,v


def p04(project,scratch):
    cli(project,"experiment.py",scratch)
    equal_files(project/"evidence/results",scratch)
    first=None
    reversal_groups=0
    with (scratch/"raw.csv").open() as f:
        rows=list(csv.DictReader(f))
    for key, group in itertools.groupby(rows,lambda r:(int(r["n"]),int(r["agree"]))):
        items={}
        for r in group:
            cells=tuple(int(r[k]) for k in ("++","+-","-+","--"))
            scores=oracle(cells)
            assert scores == (Q(r["kappa"]) if r["kappa"] else None,Q(r["ac1"]))
            items[cells]=scores
        n,a=key
        assert len(items)==(a+1)*(n-a+1)
        reversal=any((u-x)*(v-y)<0 for (u,v),(x,y) in itertools.combinations(items.values(),2)
                     if u is not None and x is not None)
        if reversal:
            first=first or key
            reversal_groups+=1
    print("raw scores, reversal groups, smallest N,A",len(rows),reversal_groups,first)
    assert first==(3,2) and reversal_groups==55
    for key,extra in [('open',[]),('middle',['--r1',8,12,'--r2',8,12]),('equal',['--gap',0])]:
        r=json.loads(cli(project,'agreement.py','bounds',20,16,*extra,'--json').stdout)
        print(key,r['feasible'],[(b['min'],b['max']) for b in r['bounds'].values()])
    r=json.loads(cli(project,"agreement.py","bounds",4000,2000,"--r1",0,0,"--r2",2000,2000,"--json").stdout)
    assert r["feasible"]==1 and r["bounds"]["kappa"]["at_min"]==[[0,0,2000,2000]]
    unconstrained=(2000+1)**2
    print("feasible tables / unconstrained candidate pairs",r["feasible"],unconstrained)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",choices=["P01","P02","P03","P04"])
    parser.add_argument("revision",nargs="?",default="a3cb69b3")
    args=parser.parse_args()
    k=int(args.project[-2:])
    slug=f"{SLUGS[k-1]}--b2cf--p{k:02}"
    commit=subprocess.check_output(["git","rev-parse",args.revision],cwd=ROOT,text=True).strip()
    print("tree",commit,sys.version.split()[0],flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        entries=subprocess.check_output(["git","ls-tree","-r","-z",commit,"--",slug],cwd=ROOT)
        for entry in entries.rstrip(b"\0").split(b"\0"):
            attributes, name = entry.split(b"\t",1)
            blob = attributes.split()[-1]
            dest=folder/name.decode()
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(subprocess.check_output(["git","cat-file","blob",blob],cwd=ROOT))
        project=folder/slug
        unit=cli(project,"-m","unittest","-v")
        print(unit.stderr.splitlines()[-3:])
        [p01,p02,p03,p04][k-1](project,folder/"output")


if __name__=="__main__":
    main()
