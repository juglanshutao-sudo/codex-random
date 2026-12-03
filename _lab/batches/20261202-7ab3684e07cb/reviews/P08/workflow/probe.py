"""Independent field-ledger replay. Pass the frozen project directory."""
import csv
import hashlib
import json
import platform
import subprocess
import sys
import tempfile
from decimal import Decimal as D
from pathlib import Path

root=Path(sys.argv[1]).resolve()
print("Python",platform.python_version())
def records(path):
    with path.open(encoding="utf-8-sig",newline="") as f: return list(csv.DictReader(f))
def csv_file(path, rows):
    with path.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
def run(readings,old,new,out,transforms=None):
    args=[sys.executable,"-B",str(root/"well_datum.py"),"--readings",str(readings),"--published",str(old),"--revised",str(new),"--out",str(out)]
    if transforms: args+=["--transforms",str(transforms)]
    p=subprocess.run(args,text=True,capture_output=True)
    print("replay exit",p.returncode, p.stderr.strip())
    assert p.returncode==0
    return {r['observation']:r for r in records(out/"audit.csv")}

with tempfile.TemporaryDirectory() as folder:
    t=Path(folder)
    e=root/"examples"
    inputs=[e/k for k in ["readings.csv","published.csv","revised.csv"]]
    a=run(*inputs,t/"actual",e/"transforms.csv")
    physical={"F1A":D("5.5")-D("1.5"),"F1B":D("5.2")+D("1.2")}
    for obs,feet in physical.items():
        assert D(a[obs]["old_depth_lsd_m"]) == feet*D(".3048")
    assert (D(a["O01"]["delta_m"]),a["O02"]["status"],D(a["O03"]["old_elevation_m"])) == (D(".1"),"unchanged",D("100"))
    assert a["O05"]["transform_entry"]=="T1" and D(a["O05"]["delta_m"])==D(".1")
    print("USGS figure depths m:",a['F1A']['old_depth_lsd_m'],a['F1B']['old_depth_lsd_m'],"UTC boundary O01/O02",a['O01']['status'],a['O02']['status'])
    b=run(*inputs,t/"no-tie")
    assert not b['O05']['delta_m'] and b['O05']['status']=='review'
    print("withdrawing approved tie preserves two native elevations",b['O05']['old_elevation_m'],b['O05']['new_elevation_m'])
    new=records(inputs[2]); first=next(r for r in new if r["entry"]=="A4")
    second={**first,"entry":"A5","offset":"8","source":"independent-later-signed-survey"}
    csv_file(t/"two.csv",[*new,second])
    one=run(inputs[0],inputs[1],t/"two.csv",t/"double")
    upcoming=records(t/"double/prospective.csv")
    o3=next(r for r in upcoming if r['observation']=='O03')
    print("before two mutually incompatible, same-start prospective warrants:", {k:o3.get(k) for k in ('status','reason','later_prospective_entry')})
    print("at disputed start:",one['O04']['status'],one['O04']['reason'])
    # Remove the active historical record only. The actual future warrant remains signed.
    new=[r for r in new if r["entry"]!="A3"]
    csv_file(t/"gap.csv",new)
    two=run(inputs[0],inputs[1],t/"gap.csv",t/"gap-result")
    print("historical revision has a gap:",two['O03']['status'],two['O03']['reason'],"later",two['O03']['later_prospective_entry'])
    print("historical O03 in prospective.csv:", "O03" in {r['observation'] for r in records(t/"gap-result/prospective.csv")})
    if "--strict" in sys.argv:
        all_fields=" ".join(str(v) for v in o3.values())
        assert "A4" in all_fields and "A5" in all_fields
        assert "A4" in two['O03']['later_prospective_entry'] or "A4" in str(two['O03'])
