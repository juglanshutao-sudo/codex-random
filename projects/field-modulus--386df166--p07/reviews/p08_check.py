"""Independent black-box checks. Run in either the frozen checkout or current project."""
import csv
import io
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
entry = root / "field_modulus.py"
sample = (root / "examples/kakioka.min").read_text()
ctl = (root / "examples/controls.min").read_text()
header = ctl[:ctl.index("2024-02")]
def run(name, data, args=()):
    process = subprocess.run([sys.executable, str(entry), "-", *args], input=data, capture_output=True, text=True)
    rows = list(csv.DictReader(io.StringIO(process.stdout)))
    print(name, "exit",process.returncode, "rows",len(rows), process.stderr.strip())
    for row in rows[:2]:
        print(" ", row["date"], row["vector_nt"], row["difference_nt"], row["quality"], row["indicators"])
    return process, rows

res, rows = run("Kakioka official",sample)
assert res.returncode == 0 and len(rows)==2
assert rows[0]["difference_nt"] == "0.081632" and set(r["quality"] for r in rows)=={"provenance_unknown"}
res, rows = run("Independent HDZF",ctl,["--f-source","independent"])
assert [r["quality"] for r in rows] == ["within","exceeds","exceeds","unavailable"]
res, rows = run("Invalid DOY",ctl.replace(" 060 ", " 061 ",1))
assert res.returncode == 2 and not res.stdout
res, rows = run("Calculated F",ctl,["--f-source","calculated"])
assert rows[0]["quality"] == "dependent"
run("Decimal threshold ties",header +
    "2024-02-29 00:00:00.000 060 0 300 400 499.900\n2024-02-29 00:01:00.000 060 0 300 400 499.899\n",["--f-source","independent","--tolerance","0.1"])
run("WDC concatenated block",ctl + sample)

if "--v3" in sys.argv:
    result, rows = run("Malformed second block",ctl + sample.replace("KAKY","KAKX",1))
    assert result.returncode == 2 and result.stdout == ""
    _, rows = run("Two layouts revisited",ctl + sample)
    assert [(r['block'],r['station'],r['reported']) for r in rows] == [('1','TST','DHZF')]*4 + [('2','KAK','XYZF')]*2
    gh = header.replace("DHZF","DHZG").replace("TSTF","TSTG")
    result, rows = run("Reported G and encoded missing vector",
          gh + "2024-02-29 00:01:00.000 060 0 300 400 -0.50\n2024-02-29 00:02:00.000 060 0 99999.00 400 -500.50\n")
    assert result.returncode == 0 and rows[0]["quality"] == "within"
    assert rows[1]["reported_g_nt"] == "-500.500000" and rows[1]["difference_nt"] == "" and rows[1]["quality"] == "unavailable"
