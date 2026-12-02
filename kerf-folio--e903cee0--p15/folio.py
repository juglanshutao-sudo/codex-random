#!/usr/bin/env python3
"""Kerf Folio · make, measure and archive a calibrated fit coupon."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import tempfile
from xml.etree import ElementTree as ET

from drawing import coupon, pair, serialize
from inspect_sheet import inspect
from record import FACTORS, FITS, check_observation, new, q, require, selection, validate, wording


def write_atomic(path, text):
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="\n", dir=path.parent,
                                      prefix="."+path.name+".", delete=False) as temp:
        tmp=Path(temp.name)
        try:
            temp.write(text)
            temp.flush()
            os.fsync(temp.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


@contextmanager
def edit_lock(path):
    lock=path.with_name(path.name+".lock")
    try:
        handle=lock.open("x")
    except FileExistsError:
        raise ValueError(f"record is busy: {lock.name}") from None
    try:
        with handle:
            handle.write(str(os.getpid()))
        yield
    finally:
        lock.unlink(missing_ok=True)


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    subs=p.add_subparsers(dest="action",required=True)
    start=subs.add_parser("new",help="create a new coupon record")
    start.add_argument("record",type=Path)
    start.add_argument("--unit",choices=FACTORS, default="mm")
    start.add_argument("--count",type=int,default=7)
    for k in ("stock","kerf","step"):
        start.add_argument("--"+k,type=float,required=True,help="dimension in the declared input unit")
    for k in ("machine","material","source"):
        start.add_argument("--"+k,required=True)
    desc={"coupon":"export the numbered test comb","log":"append a fit observation",
          "select":"save the compensation from an observation","pair":"export mating tab and slot",
          "check":"verify an exported SVG against its record","show":"read the calibration record"}
    for action, msg in desc.items():
        sub=subs.add_parser(action,help=msg)
        sub.add_argument("record",type=Path)
        if action in ("coupon","pair","check"):
            sub.add_argument("svg",type=Path)
        if action == "pair":
            sub.add_argument("--width",type=float,help="nominal finished cut tab width in the record's input unit; default: stock")
        if action == "log":
            sub.add_argument("slot",type=int)
            sub.add_argument("fit",choices=FITS)
            sub.add_argument("--opening",type=float,help="measured opening in the record's input unit")
            sub.add_argument("--source",required=True,help="measurement tool, operator or observation context")
        if action == "select":
            sub.add_argument("observation",type=int)
            sub.add_argument("--kerf-from", type=int, nargs="+", metavar="ID",
                             help="take median full kerf from these measured observations in this record")
    return p


def read(path):
    return validate(json.loads(path.read_text(encoding="utf-8")))


def dump(obj):
    return json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+"\n"


def main():
    p=parser()
    args=p.parse_args()
    path=args.record
    try:
        require(path.suffix.lower()==".json", "record path must end in .json")
        if args.action in ("new","log","select"):
            with edit_lock(path):
                if args.action == "new":
                    require(not path.exists(), "that record already exists; choose a new filename")
                    r=new(args)
                    message=f"Created {path}."
                else:
                    r=read(path)
                    if args.action=="log":
                        opening=None if args.opening is None else q(args.opening*FACTORS[r["unit"]])
                        obs=dict(slot=args.slot, fit=args.fit, opening_mm=opening, source=wording(args.source))
                        check_observation(r,obs)
                        r["observations"].append(obs)
                        message=f"Logged observation {len(r['observations'])} for slot {args.slot}."
                    else:
                        r["selection"]=selection(r,args.observation,args.kerf_from)
                        message=dump(r["selection"]).strip()
                write_atomic(path,dump(validate(r)))
            print(message)
        else:
            r=read(path)
            if args.action=="show":
                print(dump(r),end="")
                return
            require(args.svg.suffix.lower()==".svg","sheet path must end in .svg")
            if args.action=="check":
                root=ET.parse(args.svg).getroot()
            else:
                if args.action=="coupon":
                    root=coupon(r)
                else:
                    width=r["stock_mm"] if args.width is None else q(args.width*FACTORS[r["unit"]])
                    root=pair(r,width)
                inspect(r,root)
                write_atomic(args.svg,serialize(root))
            print(dump(inspect(r,root)),end="")
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError, OSError, ET.ParseError) as exc:
        p.exit(2, f"kerf-folio: {exc}\n")


if __name__ == "__main__":
    main()
