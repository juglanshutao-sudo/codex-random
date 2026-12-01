#!/usr/bin/env python3
"""Quire Witness · inspect, look up and print sourced collation observations."""
import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

from paper import paper_files
from witness import analyse, read_record, RecordError


def json_text(obj):
    return json.dumps(obj,ensure_ascii=False,indent=2) + "\n"


def save_table(path, header, rows):
    with path.open("w",encoding="utf-8",newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(header)
        writer.writerows(rows)


def export(doc, report, dest):
    if os.path.lexists(dest):
        raise RecordError(f"output already exists: {dest}; choose a new directory")
    staging = Path(tempfile.mkdtemp(prefix=".quire-",dir=dest.parent))
    try:
        (staging / "input.json").write_text(json_text(doc),encoding="utf-8")
        (staging / "record.json").write_text(json_text(report),encoding="utf-8")
        sources = [(f"S{i}",k,v) for i,(k,v) in enumerate(report["sources"].items(),1)]
        source_ids = {k:i for i,k,_ in sources}
        save_table(staging / "sources.csv",["id","source_key","citation"],sources)
        materials, sheets, openings = [],[],[]
        for q in report["quires"]:
            def refs(n):
                return " ".join(source_ids[s] for s in n["sources"])
            by_id = {n["id"]:n for n in q["materials"]}
            for n in q["materials"]:
                materials.append([q["id"],n["id"],n["position"],n["folio"],n.get("absent_folio"),n["status"],n["form"],n["remnant"],refs(n)])
            for e in q["relations"]:
                a,b = e["ends"]
                sheets.append([q["id"],e["id"],e["certainty"],a,b,b+".v",a+".r",a+".v",b+".r",refs(e)])
            for o in q["openings"]:
                a,b = o["left"],o["right"]
                openings.append([q["id"],a+".v",by_id[a]["folio"],b+".r",by_id[b]["folio"]," ".join(o["between"])])
        save_table(staging / "materials.csv",["quire","material_id","position","folio","absent_folio","status","form","remnant","sources"],materials)
        save_table(staging / "sheets.csv",["quire","relation","certainty","first","last","outer_left","outer_right","inner_left","inner_right","sources"],sheets)
        save_table(staging / "openings.csv",["quire","verso_material","verso_folio","recto_material","recto_folio","missing_between"],openings)
        for filename,data in paper_files(report):
            (staging / filename).write_bytes(data)
        os.rename(staging,dest)
    finally:
        if staging.exists():
            shutil.rmtree(staging)


def locate(report, args):
    hits = []
    source_keys = set()
    for q in report["quires"]:
        if args.quire is not None and q["id"] != args.quire:
            continue
        for n in q["materials"]:
            if args.material is not None:
                match = n["id"] == args.material
            elif args.absent_folio is not None:
                match = n.get("absent_folio") == args.absent_folio
            else:
                match = n["folio"] == args.folio
            if not match:
                continue
            source_keys.update(n["sources"])
            links = []
            for e in q["relations"]:
                if n["id"] in e["ends"]:
                    a,b = e["ends"]
                    links.append(dict(id=e["id"],mate=b if a == n["id"] else a,
                                      certainty=e["certainty"],sources=e["sources"]))
                    source_keys.update(e["sources"])
            hits.append(dict(quire=q["id"],material=n,relations=links))
    return dict(object=report["object"], hits=hits, sources={k:v for k,v in report["sources"].items() if k in source_keys})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action",required=True)
    show = sub.add_parser("show",help="summarize a validated field record")
    find = sub.add_parser("locate",help="look up an exact folio or quire-local material")
    dump = sub.add_parser("export",help="write CSV, JSON and A4 plates to a new directory")
    for p in (show,find,dump):
        p.add_argument("record",type=Path)
    group = find.add_mutually_exclusive_group(required=True)
    group.add_argument("--folio",help="exact current folio label (return all matches)")
    group.add_argument("--absent-folio",help="exact number assigned to missing or superseded material")
    group.add_argument("--material",help="position or original, e.g. 5.original; requires --quire")
    find.add_argument("--quire",help="exact quire identifier")
    dump.add_argument("directory",type=Path)
    args = parser.parse_args(argv)
    if args.action == "locate" and args.material is not None and args.quire is None:
        parser.error("--material requires --quire")
    try:
        doc = read_record(args.record)
        report = analyse(doc)
        if args.action == "locate":
            result = locate(report,args)
            print(json_text(result),end="")
            return 0 if result["hits"] else 1
        if args.action == "export":
            export(doc,report,args.directory)
            print(f"Exported {args.directory}")
        else:
            print(report["object"])
            for q in report["quires"]:
                leaves = [n for n in q["materials"] if n["status"] != "superseded"]
                missing = sum(n["status"]=="missing" for n in leaves)
                attested = sum(e["certainty"]=="attested" for e in q["relations"])
                print(f"Quire {q['id']}: {len(leaves)} positions, {len(leaves)-missing} current leaves, "
                      f"{missing} missing; {attested} attested / {len(q['relations'])-attested} proposed pairs")
        return 0
    except (RecordError, OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"quire: {exc}",file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

