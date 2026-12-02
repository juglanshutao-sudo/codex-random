from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run
import sys,json,csv,random
def command(*args,fail=False):
    r=run([sys.executable,"-B","detentbench.py",*map(str,args)],capture_output=True,text=True)
    if fail:
        print("exit",r.returncode,r.stderr.strip());assert r.returncode==2;return
    assert r.returncode==0,r.stderr
    return json.loads(r.stdout)
with TemporaryDirectory() as tmp:
    root=Path(tmp)
    capture=root/"turn.csv"
    samp=root/"poll.csv"
    # Real entry, default and 2-edge controls; capture CSV is separately reopened.
    model=command("synth","--periods","100,200,300,400","--trace-out",capture,"--samples-out",samp,"--json")
    for v in model["runs"]:
        print("period/observed/truth/diagonal/collapsed",*[v[k] for k in ("period_us","observed_edges","truth_edges","sample_diagonals","collapsed_intervals")])
    last=model["runs"][-1]
    assert last["truth_minus_observed_edges"]==8 and last["sample_diagonals"]==0 and last["first"]["truth_gap"]["time_us"]==400
    replay=command("capture",capture,"--periods","400","--json")["runs"][0]
    assert replay["truth_edges"] is None and replay["observed_edges"]==0 and replay["reference_edges"]==8
    print("capture truth / reference",replay["truth_edges"],replay["reference_edges"])
    two=command("synth","--moves=-3","--units","edges","--resolution","2","--periods","100","--json")["runs"][0]
    print("2-edge negative remainder",two["observed_detents"]);assert two["observed_detents"]=={"whole":-1,"residual_edges":-1}
    # Unrestricted initial state, adjacent reversal, arbitrary repeats/diagonals.
    rng=random.Random(61907)
    times=[0]
    ab=[2]
    for _ in range(200):
        times.append(times[-1]+rng.randint(1,19));ab.append(rng.randrange(4))
    capture.write_text("time_us,A,B\n"+"".join(f"{t},{a>>1},{a&1}\n" for t,a in zip(times,ab)))
    def step(old,new):
        pairs=[(0,1),(1,3),(3,2),(2,0)]
        return int((old,new) in pairs)-int((new,old) in pairs)
    q=command("capture",capture,"--periods","13,21,34","--phase-us","5","--json")
    for rec in q["runs"]:
        period=rec["period_us"]
        ticks=[0,*range(5,times[-1]+period,period)]
        levels=[next(v for t,v in zip(reversed(times),reversed(ab)) if t<=tick) for tick in ticks]
        expected=sum(map(step,levels,levels[1:]))
        diag=sum((a^b)==3 for a,b in zip(levels,levels[1:]))
        assert expected==rec["observed_edges"] and diag==rec["sample_diagonals"] and len(ticks)==rec["samples"]
        print("independent manual-pair decoder",period,"phase 5",len(ticks),expected,diag)
    # Distinct simultaneous-bit changes re-anchor without displacement.
    capture.write_text("time_us,A,B\n0,0,0\n10,1,1\n20,1,0\n30,1,1\n")
    for phase in (0,2):
        r=command("capture",capture,"--periods","10","--phase-us",phase,"--json")["runs"][0]
        print("diagonal and reversal",phase,r["observed_edges"],r["reference_diagonals"],r["last_sample_us"])
        assert r["observed_edges"]==0 and r["reference_diagonals"]==1
    capture.write_text("time_us,A,B\n0,0,0\n4,0,1\n4,1,0\n")
    command("capture",capture,"--json",fail=True)
    command("synth","--edge-us","10","--bounce-us","5","--json",fail=True)
    command("synth","--periods","10","--phase-us","10","--json",fail=True)
    bounce_csv=root/"bounce.csv"
    clean=command("synth","--moves=1","--units","edges","--edge-us","10","--periods","2","--json")["runs"][0]
    bounce=command("synth","--moves=1","--units","edges","--edge-us","10","--bounce-us","2","--periods","2","--samples-out",bounce_csv,"--json")["runs"][0]
    with bounce_csv.open() as f:
        at=[(int(r["time_us"]), int(r["observed_edges"]), int(r["truth_edges"])) for r in csv.DictReader(f) if int(r["time_us"])>=10]
    print("contact rebounds; final control agrees",at,clean["observed_edges"],bounce["observed_edges"])
    assert at==[(10,1,1),(12,0,1),(14,1,1)] and bounce["first"]["truth_gap"]["time_us"]==12 and "truth_gap" not in clean["first"]
