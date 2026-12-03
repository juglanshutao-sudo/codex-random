"""Regenerate pathological but legitimate PDF ink names; reopen every raw TIFF."""
import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import pikepdf as p
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from separations import diagnostic_lines, plate_name

def check(tmp):
    singletons=["Warm/Red","Café","Warning Red","Amber #1","Amber(opaque)","60%","Warm%2FRed"]
    for i,pair in enumerate([(n,"Violet") for n in singletons]+[("Warm/Red","Warm%2FRed")]):
        data=tmp/f"names-{i}.pdf"
        order=tmp/f"order-{i}.json"
        out=tmp/f"receipt-{i}"
        with p.open(ROOT/"samples/control/two-inks.pdf") as pdf:
            color=pdf.pages[0].obj.Resources.XObject.Marks.Resources.ColorSpace
            for j,key in enumerate(("/A","/V")):
                name=p.Name("/"+pair[j])
                color[key][1]=name
                color.Both[1][j]=name
            pdf.save(data,fix_metadata_version=False,deterministic_id=True)
        job=json.loads((ROOT/"samples/control/job.json").read_text())
        job["allowed_spots"]=list(pair)
        order.write_text(json.dumps(job,ensure_ascii=False))
        proc=subprocess.run([sys.executable,"-B",str(ROOT/"witness.py"),str(data),str(order),"--out",str(out)],capture_output=True,text=True)
        assert proc.returncode==0,(pair,proc.stdout,proc.stderr)
        receipt=json.loads((out/"receipt.json").read_text())
        spots=[p for c in receipt["checks"] if c["rule"]=="ink.rendered" for p in c["evidence"]["plates"] if p["kind"]=="spot"]
        csv_rows=list(csv.DictReader((out/"inks.csv").open()))
        assert {s["ink"] for s in spots}==set(pair)
        for plate in spots:
            name=plate["ink"]
            assert plate["colorant_bytes_hex"]==name.encode().hex()
            row=next(r for r in csv_rows if r["ink"]==name)
            assert row["plate_status"]=="marked" and row["allowed"]=="True" and row["declared"]=="True"
            with Image.open(out/row["file"]) as im:
                assert sum(im.histogram()[:255])==int(row["marked_pixels"])==3888
        print(f"PASS {pair!r}: "+", ".join(p["file"].split("/")[-1]+" => "+p["ink"]+" (3888 px)" for p in spots))
    for invalid in ["Caf%E9","Broken%2"]:
        try:
            plate_name(invalid)
        except ValueError as exc:
            print("UNRESOLVED",str(exc))
        else:
            raise AssertionError(invalid)
    normal='%%SeparationColor: "Warning Red" 100% ink = 0 19656 32760 0 CMYK'
    warning="   **** Warning: renderer substituted a color"
    assert diagnostic_lines(normal)==[] and diagnostic_lines(normal+"\n"+warning)==[warning]
    print("PASS declaration and adjacent warning classified separately")

if __name__=="__main__":
    with TemporaryDirectory() as tmp:
        check(Path(tmp))
