"""Reopen exported CSV and compare an external, AFFN-only measured spectrum cell by cell."""
import csv
from decimal import Decimal
import json
from pathlib import Path
import subprocess
import sys
import tempfile

path = Path(sys.argv[1])
lines = path.read_text(encoding="utf-8-sig").splitlines()
headers = {}
data = []
active = False
for line_no, line in enumerate(lines, 1):
    line = line.strip()
    if line.startswith("##"):
        key, val = line[2:].split("=", 1)
        headers[key] = val
        active = key == "XYDATA"
    elif active:
        x0, *values = map(Decimal, line.split())
        for i, y in enumerate(values):
            x = x0*Decimal(headers["XFACTOR"]) + i*Decimal(headers["DELTAX"])
            data.append((x,y*Decimal(headers["YFACTOR"]),line_no))
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)/"bundle"
    result = subprocess.run([sys.executable,str(Path(__file__).with_name("ordinate_relay.py")),
                             str(path),"--out",str(out)],capture_output=True,text=True)
    if result.returncode:
        sys.exit(result.stderr)
    report = json.loads((out/"checks.json").read_text())
    with (out/"spectrum.csv").open() as f:
        rows = list(csv.reader(f))[1:]
    points = [(Decimal(x),Decimal(y),int(n)) for _,x,y,_,n in rows]
    if data != points or len(points) != int(headers["NPOINTS"]):
        raise AssertionError("AFFN 独立计算与 CSV 不符")
    print(json.dumps(dict(title=report["title"], input_sha256=report["input_sha256"],
                          compared_xy_and_source_line=len(points), records=len(report["records"]),
                          first_x=report["first_x"], last_x=report["last_x"],
                          x_unit=report["x_unit"], y_unit=report["y_unit"]), indent=2))
