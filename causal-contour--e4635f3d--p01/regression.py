"""Exercise the independent reviewers' CLI cases in private temporary directories."""
import csv
import os
import subprocess
import sys
import tempfile
from decimal import Decimal
from pathlib import Path


def read(file):
    with file.open() as f:
        return list(csv.DictReader(f))


def main():
    with tempfile.TemporaryDirectory() as name:
        root=Path(name)
        env=dict(os.environ, MPLCONFIGDIR=str(root/"mpl"), XDG_CACHE_HOME=str(root/"cache"))
        def run(*args, ok=True):
            result=subprocess.run([sys.executable,"-B",*map(str,args)],env=env,capture_output=True,text=True)
            if (result.returncode==0)!=ok:
                raise RuntimeError(result.stderr or result.stdout)
            return result.stderr

        near=root/"near"
        run("study.py","--families","decay","--budgets","8","--delays","1","1.00000000000000001","--out",near)
        rows=read(near/"samples.csv")
        edge=[r for r in rows if r["offset"]=="-1"]
        assert len(rows)==186 and len(edge)==6 and all(Decimal(r["time"])==Decimal("1e-17") for r in edge)
        assert "duplicate" in run("study.py","--delays","1","1.0","--out",near,ok=False)
        print("Exact grid: 186 rows, 6 rows at t=1e-17; duplicate 1/1.0 rejected")
        for label,flags in [
            ("unregistered",["--families","decay","--delays","7","4","--budgets","16"]),
            ("odd",["--families","decay","diffusion","--delays","0","4",".25","--budgets","65"]),
            ("partial-training",["--families","decay","diffusion","--delays",".25","4","--budgets","64"]),
        ]:
            target=root/label
            run("study.py",*flags,"--jobs","2","--out",target)
            run("analyze.py",target)
            rows=read(target/"samples.csv")
            assert read(target/"holdout.csv")==[]
            if label=="unregistered":
                assert all(r["split"]=="exploratory" for r in rows if Decimal(r["delay"])==7)
            if label=="odd":
                counts={r["method"]:int(r["calls"]) for r in rows if r["status"]=="numeric"}
                assert counts=={"talbot":65,"dehoog":65,"stehfest":64}
            print(f"{label}: {len(rows)} rows; no registered verdict")


if __name__=="__main__":
    main()
