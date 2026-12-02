#!/usr/bin/env python3
"""Inspect and splice numeric LAS 2.0 passes with cell-level provenance."""
import argparse
from collections import Counter
from contextlib import contextmanager
import csv
import json
from pathlib import Path
import sys
import tempfile

from grid_quality import analyse, grid_fit
from las_data import InputError, depth_scale, display, factor, number, read_las


def obj(value, required, optional=()):
    if not isinstance(value, dict):
        raise InputError("expected JSON object")
    missing = set(required) - value.keys()
    extra = value.keys() - set(required) - set(optional)
    if missing or extra:
        raise InputError(f"missing fields {sorted(missing)}, unexpected {sorted(extra)}")
    return value


def label(value):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise InputError(f"expected nonblank text, got {value!r}")
    return value


def unique_items(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise InputError(f"repeated JSON key {k!r}")
        result[k] = v
    return result


def snap(depth, grid):
    if grid is None:
        return depth
    fit = grid_fit(depth, grid)
    if fit.count != 1:
        reason = "ambiguous grid" if fit.count else "off grid"
        raise InputError(f"{reason} at {display(depth)}; {fit.count} candidates")
    return fit.nearest


def load_plan(plan):
    cfg = json.loads(plan.read_text(encoding="utf-8"), object_pairs_hook=unique_items)
    obj(cfg, ("well","datum","depth_unit","sources","channels"), ("grid",))
    well, datum = label(cfg["well"]), label(cfg["datum"])
    depth_scale(label(cfg["depth_unit"]))
    grid = None
    if "grid" in cfg:
        g = obj(cfg["grid"], ("origin","step","tolerance"))
        grid = number(g["origin"]), number(g["step"]), number(g["tolerance"])
        if grid[1] <= 0 or grid[2] < 0:
            raise InputError("grid requires positive step and nonnegative tolerance")
    specs = cfg["sources"]
    if not isinstance(specs,dict) or not specs:
        raise InputError("sources must be a nonempty object")
    logs, identities, paths = {}, {}, set()
    for source, spec in sorted(specs.items()):
        label(source)
        obj(spec, ("file",), ("datum_evidence",))
        path = (plan.parent / label(spec["file"])).resolve()
        if path in paths:
            raise InputError(f"duplicate input file {path}")
        paths.add(path)
        log = read_las(path)
        logs[source] = log
        if log.header.get(("W","WELL"), ("",""))[1] != well:
            raise InputError(f"{source}: WELL mismatch; expected {well!r}")
        refs = [log.header[k][1] for k in (("W","LMF"),("P","LMF")) if k in log.header and log.header[k][1]]
        if any(ref.casefold() != datum.casefold() for ref in refs):
            raise InputError(f"{source}: LMF {refs!r} conflicts with datum {datum!r}")
        if not refs and not (isinstance(spec.get("datum_evidence"), str) and spec["datum_evidence"].strip()):
            raise InputError(f"{source}: missing LMF; declare datum_evidence")
        for k in ("UWI","API"):
            ident = log.header.get(("W",k), ("",""))[1]
            if ident and k in identities and ident != identities[k]:
                raise InputError(f"{source}: conflicting {k} {ident!r}, expected {identities[k]!r}")
            if ident:
                identities[k] = ident
    channels, used = {}, set()
    if not isinstance(cfg["channels"], list) or not cfg["channels"]:
        raise InputError("channels must be a nonempty array")
    for channel in cfg["channels"]:
        obj(channel, ("name","unit","priority"))
        name, target = label(channel["name"]), label(channel["unit"])
        if name in channels or name.lower() == "depth":
            raise InputError(f"duplicate or reserved channel name {name!r}")
        priority = channel["priority"]
        if not isinstance(priority,list) or not priority:
            raise InputError(f"{name}: empty priority")
        mapped = []
        for entry in priority:
            obj(entry, ("source","curve"), ("occurrence",))
            source = label(entry["source"])
            mnemonic = label(entry["curve"]).upper()
            if source not in logs:
                raise InputError(f"{name}: unknown source {source!r}")
            options = [(i,c) for i,c in enumerate(logs[source].curves) if i and c.name == mnemonic]
            occurrences = [c.occurrence for _,c in options]
            if len(options) > 1 and "occurrence" not in entry:
                raise InputError(f"{source} {logs[source].path.name}: ambiguous {mnemonic}, occurrences {occurrences}")
            selected = entry.get("occurrence",1)
            if type(selected) != int or selected not in occurrences:
                raise InputError(f"{source}: {mnemonic} occurrence {selected!r} unavailable; options {occurrences}")
            i,c = next(pair for pair in options if pair[1].occurrence == selected)
            if any(s == source and j == i for s,j,_ in mapped):
                raise InputError(f"{name}: repeated candidate {source}/{mnemonic}#{selected}")
            try:
                ratio = factor(c.unit, target)
            except InputError as e:
                raise InputError(f"{name}: {source}/{mnemonic}#{selected}: {e}") from e
            mapped.append((source,i,ratio))
            used.add(source)
        channels[name] = mapped
    if used != set(logs):
        raise InputError(f"source without mapped channel: {sorted(set(logs)-used)}")
    return cfg, logs, grid, channels


def index_rows(cfg, logs, grid):
    indexed = {}
    output_scale = depth_scale(cfg["depth_unit"])
    for source, log in logs.items():
        points = {}
        scale = depth_scale(log.curves[0].unit)/output_scale
        for row in log.records:
            measured = row.depth*scale
            try:
                aligned = snap(measured, grid)
            except InputError as e:
                raise InputError(f"{source}:{row.first}: {e}") from e
            if aligned in points:
                raise InputError(f"{source}: lines {points[aligned][0].first} and {row.first} map to same grid depth {display(aligned)}")
            points[aligned] = row, measured
        indexed[source] = points
    return indexed


@contextmanager
def new_report(dest):
    if dest.exists():
        raise InputError(f"output exists: {dest}; choose a new directory")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".pass-splice-",dir=dest.parent) as temp:
        staging = Path(temp)/"report"
        staging.mkdir()
        yield staging
        staging.rename(dest)


def diagnose(plan, dest):
    cfg, logs, grid, _ = load_plan(plan)
    if grid is None:
        raise InputError("grid-check requires a grid with origin, step and tolerance")
    with new_report(dest) as staging:
        return analyse(cfg, logs, grid, staging)


def write_report(plan, dest):
    cfg, logs, grid, channels = load_plan(plan)
    indexed = index_rows(cfg, logs, grid)
    depths = sorted(set().union(*(p.keys() for p in indexed.values())))
    units = {c["name"]: c["unit"] for c in cfg["channels"]}
    counts = Counter()
    with new_report(dest) as staging:
        with (staging/"depth.csv").open("w",newline="",encoding="utf-8") as f, \
             (staging/"sources.csv").open("w",newline="",encoding="utf-8") as p, \
             (staging/"issues.csv").open("w",newline="",encoding="utf-8") as e:
            table, trail, issues = [csv.writer(s,lineterminator="\n") for s in (f,p,e)]
            table.writerow(["depth",*channels])
            trail.writerow(["depth","target","rank","source","curve","occurrence","column","lines","raw_depth","depth_unit","measured_depth","raw_value","source_unit","converted","unit","status"])
            issues.writerow(["depth","target","event","selected_source","valid_candidates"])
            for depth in depths:
                d = display(depth)
                output = [d]
                for target, priority in channels.items():
                    candidates, valid = [], []
                    for rank,(source,i,multiplier) in enumerate(priority,1):
                        log = logs[source]
                        curve = log.curves[i]
                        pos = indexed[source].get(depth)
                        raw_depth = measured = raw = converted = lines = ""
                        status = "absent"
                        if pos:
                            row, coord = pos
                            lines = str(row.first) if row.first == row.last else f"{row.first}-{row.last}"
                            raw_depth, measured, raw = row.raw[0], display(coord), row.raw[i]
                            status = "null"
                            if row.values[i] != log.null:
                                converted = display(row.values[i]*multiplier)
                                status = "alternate" if valid else "selected"
                                valid.append((rank,source,converted))
                        candidates.append([d,target,rank,source,curve.name,curve.occurrence,i+1,lines,raw_depth,log.curves[0].unit,measured,raw,curve.unit,converted,units[target],status])
                    trail.writerows(candidates)
                    winner = valid[0][1] if valid else ""
                    output.append(valid[0][2] if valid else "")
                    events = []
                    if not valid:
                        events.append("no_source")
                    elif valid[0][0] > 1:
                        events.append("fallback")
                    if len({v for _,_,v in valid}) > 1:
                        events.append("conflict")
                    for event in events:
                        issues.writerow([d,target,event,winner,len(valid)])
                        counts[event] += 1
                table.writerow(output)
        manifest = {"well":cfg["well"],"datum":cfg["datum"],"depth_unit":cfg["depth_unit"],"grid":cfg.get("grid"),
                    "channels":cfg["channels"],"depth_rows":len(depths),"events":dict(sorted(counts.items())),
                    "inputs":{s:{**cfg["sources"][s], "sha256":log.checksum, "rows":len(log.records),
                                 "LAS_NULL":display(log.null)} for s,log in logs.items()}}
        (staging/"manifest.json").write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    inspect = sub.add_parser("inspect",help="list identities, index and curve occurrences")
    inspect.add_argument("file",type=Path)
    merge = sub.add_parser("merge",help="merge inputs into a new report directory")
    merge.add_argument("plan",type=Path)
    merge.add_argument("output",type=Path)
    check = sub.add_parser("grid-check",help="diagnose alignment and all grid failures (exit 3 if unsuitable)")
    check.add_argument("plan",type=Path)
    check.add_argument("output",type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "inspect":
            log = read_las(args.file)
            print(f"{log.path.name}  rows={len(log.records)}  NULL={display(log.null)}  sha256={log.checksum}")
            for sec,k in (("W","WELL"),("W","UWI"),("W","API"),("W","LMF"),("P","LMF")):
                if (sec,k) in log.header:
                    print(f"~{sec} {k} = {log.header[sec,k][1]}")
            for i,c in enumerate(log.curves,1):
                print(f"{i:3}  {c.name}#{c.occurrence}  {c.unit}  {c.description}")
        elif args.command == "grid-check":
            result = diagnose(args.plan,args.output)
            print(f"mergeable={result['mergeable']} · {len(result['sources'])} sources · {args.output}")
            if not result["mergeable"]:
                return 3
        else:
            result = write_report(args.plan,args.output)
            print(f"{result['depth_rows']} depths [{result['depth_unit']}] · {len(result['channels'])} channels · {result['events']}")
    except (ValueError,OSError) as e:
        print(f"pass-splice: {e}",file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
