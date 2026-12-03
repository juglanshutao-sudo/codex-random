"""Validate a reported annular-width interval on the specified continuous domain.
No calls/imports into the solver; consumes only the CSV and the supplied partition.
"""
import argparse
import csv
import hashlib
import io
import json
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from math import isqrt
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def on_grid(value, tick):
    q = Fraction(value) / tick
    require(q.denominator == 1, "value is off the certificate grid")
    return q.numerator


def up_root(n):
    return 1 + isqrt(n-1) if n else 0


def lower_for_leaf(points, box):
    x0,x1,y0,y1 = box
    corner_distances = []
    minimum_distances = []
    for _,px,py in points:
        nearest_x = min(x1,max(x0,px))
        nearest_y = min(y1,max(y0,py))
        minimum_distances.append((px-nearest_x)**2 + (py-nearest_y)**2)
        corner_distances.append(max((px-x)**2+(py-y)**2 for x in (x0,x1) for y in (y0,y1)))
    return max(0, isqrt(max(minimum_distances)) - up_root(min(corner_distances)))


def child_boxes(box):
    x0,x1,y0,y1 = box
    wide, high = x1-x0, y1-y0
    require(max(wide,high) >= 2, "split at arithmetic limit")
    if wide >= high:
        pivot = x0 + wide//2
        return (x0,pivot,y0,y1), (pivot,x1,y0,y1)
    pivot = y0 + high//2
    return (x0,x1,y0,pivot), (x0,x1,pivot,y1)


def verify(csv_bytes, packet, box, tolerance, unit):
    require(packet["format"] == "annulus-cover/1", "unsupported certificate format")
    require(hashlib.sha256(csv_bytes).hexdigest() == packet["input_sha256"], "CSV digest mismatch")
    report = packet["result"]
    require(list(map(Fraction,report["box"])) == list(map(Fraction,box)), "center box mismatch")
    require(report["unit"] == unit and Fraction(report["tolerance"]) == Fraction(tolerance) >= 0,
            "unit or optimization tolerance mismatch")
    tick = Fraction(report["arithmetic_tick"])
    require(tick > 0,"non-positive tick")
    def as_int(value):
        return on_grid(value, tick)
    root = tuple(map(as_int,box))
    x0,x1,y0,y1 = root
    cx,cy = map(as_int,report["center"])
    require(x0 <= cx <= x1 and y0 <= cy <= y1, "infeasible center")
    reader = csv.DictReader(io.StringIO(csv_bytes.decode("utf-8-sig"),newline=""),strict=True)
    require(sorted(reader.fieldnames or []) == ["id","x","y"],"invalid CSV header")
    points = []
    minimum_places = max(0, *(-Decimal(str(v)).as_tuple().exponent for v in (*report["box"],report["tolerance"])))
    for row in reader:
        require(None not in row and all(row.values()), "invalid input row")
        for v in (row["x"], row["y"]):
            minimum_places = max(minimum_places, -Decimal(v).as_tuple().exponent)
        points.append((row["id"].strip(), as_int(row["x"]), as_int(row["y"])))
    tick_denominator = tick.denominator
    require(tick.numerator == 1 and str(tick_denominator) == "1" + "0" * (len(str(tick_denominator))-1)
            and tick <= Fraction(1,10**(minimum_places+12)), "invalid arithmetic resolution")

    require(points and len(points) == report["sample_count"],"sample count mismatch")
    require(len({p[0] for p in points}) == len(points) and all(p[0] for p in points),"invalid point IDs")
    squares = [(x-cx)**2+(y-cy)**2 for _,x,y in points]
    near,far = min(squares),max(squares)
    upper = 0 if near == far else up_root(far)-isqrt(near)
    require(as_int(report["width_upper"]) == upper,"feasible width mismatch")
    for name,sq in (("inner",near),("outer",far)):
        require(list(map(as_int,report[name+"_radius"])) == [isqrt(sq),up_root(sq)],"radius mismatch")
        contacts = [p[0] for p,d in zip(points,squares) if d == sq]
        require(report[name+"_contacts"] == contacts,"active contact IDs mismatch")

    bits = packet["preorder"]
    require(isinstance(bits,str),"preorder must be a string")
    pending = [root]
    lower, splits, leaves, improvable = upper, 0, 0, 0
    for code in bits:
        require(pending,"extra partition node")
        node = pending.pop()
        if code == "1":
            left,right = child_boxes(node)
            pending.extend([right,left])
            splits += 1
        else:
            require(code == "0","unknown partition opcode")
            leaves += 1
            local = lower_for_leaf(points,node)
            lower = min(lower,local)
            if local < upper and max(node[1]-node[0],node[3]-node[2]) >= 2:
                improvable += 1
    require(not pending,"missing leaf in domain partition")
    require(splits == report["splits"] and type(report["budget"]) is int and splits <= report["budget"],
            "split count or budget mismatch")
    require(as_int(report["width_lower"]) == lower,"global lower bound mismatch")
    gap = upper-lower
    require(as_int(report["gap"]) == gap,"gap mismatch")
    if gap <= as_int(tolerance):
        reason = "tolerance"
    elif improvable:
        require(splits == report["budget"], "unspent budget with refinable boxes")
        reason = "budget"
    else:
        reason = "arithmetic_resolution"
    require(report["termination"] == reason,"termination reason mismatch")
    return {"verified":True,"unit":unit,"width_lower":report["width_lower"],"width_upper":report["width_upper"],
            "termination":reason,"splits":splits,"coverage_leaves":leaves,"refinable_below_upper":improvable}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv",type=Path)
    ap.add_argument("certificate",type=Path)
    ap.add_argument("--box",nargs=4,required=True)
    ap.add_argument("--tol",required=True)
    ap.add_argument("--unit",required=True)
    args=ap.parse_args()
    try:
        packet=json.loads(args.certificate.read_text(encoding="utf-8"))
        status=verify(args.csv.read_bytes(),packet,args.box,args.tol,args.unit)
    except (OSError,InvalidOperation,ValueError,TypeError,KeyError,IndexError,ZeroDivisionError,AttributeError,csv.Error) as exc:
        ap.error(str(exc))
    print(json.dumps(status,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
