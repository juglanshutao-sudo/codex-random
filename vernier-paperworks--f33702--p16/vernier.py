#!/usr/bin/env python3
"""Build, simulate and read sliding paper scales. All distances are in mm."""
import argparse
import csv
from fractions import Fraction as F
import io
import json
from pathlib import Path
import re
import sys
import tempfile
from calibration import measured_interval
from model import Kit, forward, inverse
from paper import display, specimen

FORMAT = "vernier-paperworks/1"


def amount(raw):
    if type(raw) not in (str, int) or not re.fullmatch(r"-?(?:\d{1,12}(?:\.\d{1,12})?|\d{1,12}/\d{1,12})", str(raw)):
        raise ValueError("use a decimal or fraction with at most 12 digits per component")
    try:
        return F(raw)
    except ZeroDivisionError as exc:
        raise ValueError("a fraction denominator must be nonzero") from exc


def saved_amount(raw):
    # Sessions store canonical fractions. A legal 12-place input can turn into a
    # 24-digit numerator over 10^12, which is longer than the CLI fraction grammar.
    if isinstance(raw,str) and re.fullmatch(r"-?\d{1,24}/[1-9]\d{0,12}",raw):
        value = F(raw)
        if abs(value) < 10**12 and 10**12 % value.denominator == 0:
            return value
    return amount(raw)


def session(kit, x, tol):
    forward(kit, x, tol)
    return dict(format=FORMAT, direction=kit.direction, pitch_mm=str(kit.pitch),
                divisions=kit.divisions, travel_steps=kit.travel_steps,
                displacement_mm=str(x), tolerance_mm=str(tol))


def reopen(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    fields = {"format","direction","pitch_mm","divisions","travel_steps","displacement_mm","tolerance_mm"}
    if not isinstance(data, dict) or set(data) != fields or data["format"] != FORMAT:
        raise ValueError("expected a vernier-paperworks/1 session with its seven declared fields")
    k = Kit(data["direction"], saved_amount(data["pitch_mm"]), data["divisions"], data["travel_steps"])
    x, tol = saved_amount(data["displacement_mm"]), saved_amount(data["tolerance_mm"])
    forward(k, x, tol)
    return k, x, tol


def encode(data):
    return (json.dumps(data, indent=2, default=str, ensure_ascii=False)+"\n").encode()


def observed(raw):
    try:
        if ":" not in raw:
            return int(raw), None
        j, m = raw.split(":")
        return int(j), int(m)
    except ValueError as exc:
        raise ValueError("use J or J:M for each --mark, e.g. 7:-4") from exc


def build(kit, x, tolerance, out):
    read = forward(kit,x,tolerance)
    marks = io.StringIO(newline="")
    writer = csv.DictWriter(marks, fieldnames=read["ledger"][0].keys(),lineterminator="\n")
    writer.writeheader()
    writer.writerows(read["ledger"])
    sheets = {"kit":specimen(kit), "assembly":specimen(kit,x,read["matches"])}
    files = {"session.json":encode(session(kit,x,tolerance)), "reading.json":encode(read),
             "marks.csv":marks.getvalue().encode()}
    for name, sheet in sheets.items():
        files[name+".svg"] = sheet.svg()
        files[name+".pdf"] = sheet.pdf()
    path = Path(out)
    if path.exists():
        if path.is_dir() and all((path/key).is_file() and (path/key).read_bytes()==data
                                 for key,data in files.items()):
            print(f"Reproduced {len(files)} identical files in {path}")
            return
        raise ValueError("output already exists with different contents; choose another export directory")
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as root:
        stage = Path(root)/"export"
        stage.mkdir()
        for key,data in files.items():
            (stage/key).write_bytes(data)
        stage.rename(path)
    print(f"Wrote {len(files)} files to {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="cmd",required=True)
    new = cmds.add_parser("new",help="create a shareable session JSON file")
    new.add_argument("file",type=Path)
    new.add_argument("--direction",choices=["direct","retrograde"],default="direct")
    new.add_argument("--pitch",default="5",help="main pitch in mm")
    new.add_argument("--divisions",type=int,default=10)
    new.add_argument("--travel-steps",type=int,default=18,help="maximum J0 travel in main divisions")
    qread = cmds.add_parser("read",help="move J0 and list the apparent coincidences")
    solve = cmds.add_parser("solve",help="invert observed slider marks, optionally paired to a main mark")
    solve.add_argument("--mark",action="append",required=True,help="J or J:M (repeat for simultaneous observations)")
    solve.add_argument("--window",nargs=2,metavar=("LOW","HIGH"),help="closed coarse displacement range, mm")
    cal = cmds.add_parser("calibrate", help="infer physical displacement using measured 50 mm gauge lengths")
    cal.add_argument("--main-gauge", required=True, help="measured horizontal gauge on the fixed strip sheet, mm")
    cal.add_argument("--slider-gauge", help="gauge on a separately printed slider sheet; omit for a common sheet scale")
    cal.add_argument("--gauge-error", default="0", help="symmetric bound on each supplied gauge measurement, mm")
    cal.add_argument("--mark", action="append", required=True, help="numbered J:M coincidence; repeat for simultaneous observations")
    export = cmds.add_parser("export",help="generate cut sheet, assembled view, ledger and exact saved session")
    export.add_argument("--out",type=Path,required=True)
    for cmd in (qread,solve,cal,export):
        cmd.add_argument("file",type=Path,help="saved session JSON")
    for cmd in (new,qread,solve,cal,export):
        cmd.add_argument("--tolerance",help="largest accepted absolute line gap, mm")
    for cmd in (new,qread,export):
        cmd.add_argument("--at",help="displacement of slider zero, mm")
    qread.add_argument("--json",action="store_true",help="include every line's nearest mark and passing pairs")
    args = parser.parse_args()
    try:
        if args.cmd=="new":
            k = Kit(args.direction,amount(args.pitch),args.divisions,args.travel_steps)
            x = amount(args.at) if args.at is not None else F(0)
            t = amount(args.tolerance) if args.tolerance is not None else F(0)
            data = encode(session(k,x,t))
            # Exclusive creation protects an existing saved lesson.
            with args.file.open("xb") as out:
                out.write(data)
            print(args.file)
            return
        k, x, t = reopen(args.file)
        if getattr(args,"at",None) is not None:
            x = amount(args.at)
        if args.tolerance is not None:
            t = amount(args.tolerance)
        if args.cmd == "solve":
            window = tuple(amount(w) for w in args.window) if args.window else None
            result = inverse(k,[observed(mark) for mark in args.mark],t,window)
            print(encode(result).decode(),end="")
        elif args.cmd == "calibrate":
            moving = amount(args.slider_gauge) if args.slider_gauge is not None else None
            result = measured_interval(k, [observed(mark) for mark in args.mark], t,
                                       amount(args.main_gauge), moving, amount(args.gauge_error))
            print(encode(result).decode(), end="")
        elif args.cmd == "export":
            build(k,x,t,args.out)
        else:
            result = forward(k,x,t)
            if args.json:
                print(encode(result).decode(),end="")
            else:
                print(f"{k.direction.capitalize()}   J0 = {display(x)} mm   tolerance = {display(t)} mm")
                print("   J     M     signed gap (mm)     nominal displacement (mm)")
                for row in result["matches"]:
                    print(f"{row['j']:4d}  {row['m']:4d}  {display(row['signed_gap_mm']):>16}  {display(row['nominal_mm']):>24}")
                print(f"{len(result['matches'])} admitted pairs / {len(result['distinct_nominals_mm'])} distinct nominal readings")
    except (ValueError,OSError) as exc:
        parser.exit(2,f"vernier: {exc}\n")


if __name__=="__main__":
    main()
