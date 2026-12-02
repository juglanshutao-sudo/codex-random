#!/usr/bin/env python3
"""Offline arrangement workbench for 15-note hand-cranked music boxes."""
import argparse
import csv
import json
from pathlib import Path
import os
import shutil
import sys
import tempfile

from score import ScoreError, arrange, fresh, load, validate
from listen import synth
from printstrip import write_print


def save(path, data):
    with Path(path).open("x", encoding="utf-8") as f:
        json.dump(data,f,indent=2,ensure_ascii=False)
        f.write("\n")


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        records = csv.DictReader(f)
        cols = records.fieldnames or []
        if not {"id","pitch","tick"} <= set(cols) or len(cols)!=len(set(cols)) or set(cols)-{"id","pitch","tick","window","locked","omit"}:
            raise ScoreError("CSV expects id,pitch,tick plus optional window,locked,omit")
        notes = []
        for i, row in enumerate(records,2):
            try:
                if None in row or any(v is None for v in row.values()):
                    raise ValueError("incorrect column count")
                n = dict(id=row["id"],pitch=row["pitch"],tick=int(row["tick"]),window=int(row.get("window") or 0))
                for k in ("locked","omit"):
                    val = (row.get(k) or "false").lower()
                    if val not in ("true","false"):
                        raise ValueError(f"{k} must be true or false")
                    n[k] = val=="true"
                notes.append(n)
            except ValueError as ex:
                raise ScoreError(f"CSV row {i}: {ex}") from ex
    return notes


def render(data, out, cap):
    rows = arrange(data,cap)
    geo = validate(data)
    if out.exists():
        raise ScoreError(f"output already exists: {out}; choose a new folder")
    parent = out.parent
    if not parent.is_dir():
        raise ScoreError(f"output parent does not exist: {parent}")
    stage = Path(tempfile.mkdtemp(prefix=".stripwright-",dir=parent))
    try:
        save(stage/"project.json",data)
        save(stage/"settings.json",dict(window_cap=cap))
        columns = ["id","pitch","source_tick","final_tick","delta_tick","locked","result"]
        with (stage/"changes.csv").open("w",encoding="utf-8",newline="") as f:
            w = csv.DictWriter(f,columns)
            w.writeheader()
            w.writerows(rows)
        write_print(stage,rows,geo,data["machine"]["reverse"],data["title"],cap)
        before = [(r["source_tick"],r["pitch"]) for r in rows]
        after = [(r["final_tick"],r["pitch"]) for r in rows if r["final_tick"] is not None]
        end = max((t for t,p in before+after),default=0)
        synth(stage/"source.wav",before,data["timing"],end)
        synth(stage/"arranged.wav",after,data["timing"],end)
        summary = dict(title=data["title"],events=len(rows),holes=len(after),window_cap=cap,
            shifted=sum(r["result"]=="shifted" for r in rows),
            spacing_omitted=sum(r["result"]=="spacing-omitted" for r in rows),
            user_omitted=sum(r["result"]=="user-omitted" for r in rows),
            timing_sse_ticks2=sum((r["delta_tick"] or 0)**2 for r in rows))
        save(stage/"summary.json",summary)
        os.rename(stage,out)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return summary


def cli(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest="cmd",required=True)
    init = cmd.add_parser("new",help="start an editable project")
    init.add_argument("output",type=Path)
    imp = cmd.add_parser("import-csv",help="create an editable project from a CSV score")
    imp.add_argument("csv",type=Path)
    imp.add_argument("output",type=Path)
    for p in (init,imp):
        p.add_argument("--title",default="Untitled")
    edit = cmd.add_parser("edit",help="change a note, saving a new project revision")
    edit.add_argument("project",type=Path)
    edit.add_argument("id")
    edit.add_argument("output",type=Path)
    edit.add_argument("--pitch")
    edit.add_argument("--tick",type=int)
    edit.add_argument("--window",type=int)
    edit.add_argument("--locked",action=argparse.BooleanOptionalAction,default=None)
    edit.add_argument("--omit",action=argparse.BooleanOptionalAction,default=None)
    frontier = cmd.add_parser("frontier",help="compare distinct optima across permitted timing windows")
    frontier.add_argument("project",type=Path)
    for name,description in (("inspect","report every event and proposed change"),("render","create a new print and audio bundle")):
        p = cmd.add_parser(name,help=description)
        p.add_argument("project",type=Path)
        if name=="render":
            p.add_argument("output",type=Path)
        p.add_argument("--cap",type=int,default=None,help="max timing movement in ticks; default uses saved settings or 96")
    a = parser.parse_args(argv)
    if a.cmd in ("new","import-csv"):
        d = fresh(a.title)
        if a.cmd=="import-csv":
            d["notes"] = read_csv(a.csv)
        validate(d)
        save(a.output,d)
        print(f"Saved {len(d['notes'])} notes to {a.output}")
        return
    d = load(a.project)
    if a.cmd=="edit":
        matches = [n for n in d["notes"] if n["id"] == a.id]
        if not matches:
            raise ScoreError(f"unknown note {a.id}")
        for k in ("pitch","tick","window","locked","omit"):
            if getattr(a,k) is not None:
                matches[0][k] = getattr(a,k)
        validate(d)
        save(a.output,d)
        print(f"Saved revision to {a.output}")
        return
    if a.cmd=="frontier":
        outcomes = []
        maximum = max((note.get("window",0) for note in d["notes"]),default=0)
        validate(d)
        for cap in range(maximum+1):
            rows = arrange(d,cap)
            key = (sum(row["final_tick"] is not None for row in rows),
                   sum((row["delta_tick"] or 0)**2 for row in rows))
            if not outcomes or (outcomes[-1]["holes"],outcomes[-1]["sse"]) != key:
                outcomes.append(dict(cap=cap,holes=key[0],sse=key[1]))
        print(json.dumps(outcomes,indent=2))
        return
    cap = a.cap
    if cap is None:
        cap = d.get("window_cap",96)
    d["window_cap"] = cap
    if a.cmd=="inspect":
        print(json.dumps(arrange(d,cap),indent=2,ensure_ascii=False))
    else:
        print(json.dumps(render(d,a.output,cap),indent=2,ensure_ascii=False))


if __name__ == "__main__":
    try:
        cli()
    except (OSError, ValueError, csv.Error) as ex:
        print(f"Stripwright: {ex}",file=sys.stderr)
        sys.exit(2)
