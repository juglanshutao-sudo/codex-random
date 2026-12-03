"""Replay the original arithmetic defect and its correction through the CLI."""
import csv
import io
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
for file in ["boundary","boundary_shifted","below"]:
    for version, cli in [("V1","versions/v1/consensus.py"),("current","consensus.py")]:
        output=subprocess.check_output([sys.executable,str(ROOT/cli),str(ROOT/f"evidence/v2/{file}.csv"),
                                        "--scale",".1","--threshold","2"],text=True)
        rows=[r for r in csv.DictReader(io.StringIO(output)) if r["method"]=="mean_out"]
        flags=[int(r["flag"]) for r in rows]
        if version=="current":
            assert flags == ([0,0] if file=="below" else [1,1])
        print(file,version,[(r["lab"],r["score"],r.get("score_fraction"),r["flag"]) for r in rows])
