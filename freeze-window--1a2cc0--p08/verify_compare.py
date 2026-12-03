"""Check paired results against single runs and brute-force missing-day completions."""
import csv
import itertools
import os
import subprocess
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

from compare import Outcome, paired_range

ROOT=Path(__file__).resolve().parent


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def run(script, args, ok=True):
    p=subprocess.run([sys.executable,str(ROOT/script),*map(str,args)],capture_output=True,text=True,
                     env=dict(os.environ,PYTHONDONTWRITEBYTECODE="1"))
    assert p.returncode==(0 if ok else 2),(p.stdout,p.stderr)


def exhaustive():
    windows = [(set(range(begin,end+1)),limit) for begin in range(3) for end in range(begin,3)
               for limit in (-1,1)]
    checks=0
    for partial in itertools.product((None,-2,2),repeat=3):
        missing=[i for i,v in enumerate(partial) if v is None]
        outcomes=[]
        for days,limit in windows:
            gaps=set(missing)&days
            freezes=any(partial[i] is not None and partial[i]<=limit for i in days)
            state="freeze" if freezes else "unknown" if gaps else "clear"
            outcomes.append(Outcome({"window_status":state},gaps,Decimal(limit)))
        # Below both thresholds, between them, or above both is an exhaustive
        # partition of a single day's temperature for these two thresholds.
        possible=[]
        for fills in itertools.product((-2,0,2),repeat=len(missing)):
            temps=list(partial)
            for i,v in zip(missing,fills):
                temps[i]=v
            possible.append([int(all(temps[i]>limit for i in days)) for days,limit in windows])
        for a,b in itertools.product(range(len(windows)),repeat=2):
            changes={state[b]-state[a] for state in possible}
            assert paired_range(outcomes[a],outcomes[b])==(min(changes),max(changes)),(partial,a,b,changes)
            checks+=1
    print(f"All {checks} partial-temperature / window / threshold pairs matched complete enumeration.")


def main():
    exhaustive()
    with tempfile.TemporaryDirectory() as temp:
        tmp=Path(temp)
        source=ROOT/"examples"/"madison-2000-2024.csv"
        plans=ROOT/"examples"/"planting-plans.csv"
        result=tmp/"comparison"
        run("compare.py",[source,plans,result])
        for f in result.iterdir():
            assert f.read_bytes()==(ROOT/"examples"/"madison-comparison"/f.name).read_bytes()
        matrix=read(result/"scenario-years.csv")
        for i,plan in enumerate(read(plans)):
            own=tmp/f"single{i}"
            run("freeze.py",[source,own,"--start",plan["start"],"--end",plan["end"],"--threshold",plan["threshold_c"]])
            rows=[x for x in matrix if x["scenario"]==plan["scenario"]]
            assert [(x["year"],x["window_status"],x["first_window_freeze"]) for x in rows]==[
                (x["year"],x["window_status"],x["first_window_freeze"]) for x in read(own/"years.csv")]
        summaries=read(result/"paired-summary.csv")
        assert [(r["gained"],r["lost"],r["unchanged"]) for r in summaries]==[("0","14","11"),("3","7","15")]
        assert [r["observed_clear_rate_change"] for r in summaries]==["-0.56","-0.16"]
        print("Madison: all 75 scenario-years match separate runs; 14 lost vs 3 gained / 7 lost for the two alternatives.")
        sparse=tmp/"sparse.csv"
        sparse.write_text("station,date,tmin_c,qflag\nX,2023-03-01,4,\nX,2024-03-01,4,\n")
        plan=tmp/"plans.csv"
        plan.write_text("scenario,start,end,threshold_c\nbase,02-29,03-01,0\nidentical,02-29,03-01,0\nhardy,02-29,03-01,-2\n")
        run("compare.py",[sparse,plan,tmp/"sparse"])
        s=read(tmp/"sparse"/"paired-summary.csv")
        assert s[0]["common_applicable"]=="1" and s[0]["common_decided"]=="0"
        assert s[0]["observed_clear_rate_change"]=="" and s[0]["min_clear_rate_change"]==s[0]["max_clear_rate_change"]=="0.0"
        assert (s[1]["min_clear_rate_change"],s[1]["max_clear_rate_change"])==("0.0","1.0")
        print("Shared missing leap day: identical plans give [0,0], lower threshold gives [0,+1]. Common year N/A excluded; measured ratio blank.")
        run("compare.py",[source,plans,result],ok=False)
        assert len(read(result/"scenario-years.csv"))==75
        plan.write_text("scenario,start,end,threshold_c\nA,05-01,06-01,0\nA,05-01,07-01,0\n")
        run("compare.py",[source,plan,tmp/"invalid"],ok=False)
        assert not (tmp/"invalid").exists()
        print("Duplicate scenario rejected without publication; existing comparison is preserved.")


if __name__=="__main__":
    main()
