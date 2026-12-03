"""Offline round-can teardown worksheet. Python 3.10+ standard library."""
import argparse
import csv
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import zipfile
from collections import defaultdict
from datetime import datetime
from decimal import Decimal
from pathlib import Path

D = Decimal
COLUMNS = "batch head can angle field value unit source instrument".split()
MICRO = ("body_hook", "cover_hook", "width", "thickness", "tightness")
OPTICAL = ("body_hook", "optical_overlap", "thickness", "tightness")
METHODS = {"micrometer": MICRO, "optical": OPTICAL}
FACTOR = {"mm": D("1"), "in": D("25.4"), "mil": D("0.0254")}
NUM = re.compile(r"[0-9]{1,8}(?:\.[0-9]{1,10})?\Z")


def asnum(raw):
    if not NUM.fullmatch(str(raw)):
        raise ValueError(f"expected unsigned decimal, up to 8+10 digits: {raw!r}")
    return D(str(raw))


def fmt(n):
    return format(n.normalize(), "f")


def names(obj, required, optional=()):
    if not isinstance(obj, dict):
        raise ValueError("expected JSON object")
    missing = set(required) - obj.keys()
    extra = obj.keys() - set(required) - set(optional)
    if missing or extra:
        raise ValueError(f"missing keys={sorted(missing)} unknown keys={sorted(extra)}")


def words(obj, keys):
    for key in keys:
        if not isinstance(obj[key], str) or not obj[key].strip():
            raise ValueError(f"nonblank text required: {key}")


def load_plan(data):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate JSON key: {key}")
            obj[key] = value
        return obj
    p = json.loads(data, object_pairs_hook=unique, parse_float=str)
    ids = "batch product end_code spec_id".split()
    names(p, ids + ["end_plate","limits","samples"])
    words(p, ids)
    plate = p["end_plate"]
    names(plate, ["value","unit","source"])
    words(plate, ["source","unit"])
    if plate["unit"] not in FACTOR or asnum(plate["value"]) <= 0:
        raise ValueError("invalid end_plate thickness or unit")
    if not isinstance(p["limits"],dict):
        raise ValueError("limits must map fields to intervals")
    for field, limit in p["limits"].items():
        if field not in set(MICRO + OPTICAL + ("calculated_overlap",)):
            raise ValueError(f"unknown limit {field}")
        names(limit, ["unit"], ["min","max"])
        units = {"%"} if field == "tightness" else FACTOR
        if limit["unit"] not in units or len(limit) < 2:
            raise ValueError(f"invalid unit or empty limit for {field}")
        values = [asnum(limit[k]) for k in ("min","max") if k in limit]
        if values[0] > values[-1] or (field == "tightness" and values[-1] > 100):
            raise ValueError(f"invalid range: {field}")
    if not isinstance(p["samples"],list) or not p["samples"]:
        raise ValueError("samples must be a nonempty array")
    seen = set()
    for s in p["samples"]:
        keys = ["head","can","method","operator","time"]
        names(s, keys + ["angles","visual","action"])
        words(s, keys)
        if not all(isinstance(s[k],str) for k in ("visual","action")):
            raise ValueError("visual/action must be text")
        if s["can"] in seen or s["method"] not in METHODS:
            raise ValueError(f"duplicate can or invalid method: {s['can']}")
        seen.add(s["can"])
        dt = datetime.fromisoformat(s["time"])
        if not dt.tzinfo:
            raise ValueError("inspection time requires UTC offset")
        angles = s["angles"]
        if not isinstance(angles,list) or any(type(a) is not int or not 0 <= a < 360 for a in angles):
            raise ValueError("nominal angles must be integer degrees 0..359")
        if len(set(angles)) != len(angles):
            raise ValueError("duplicate nominal angles")
        if s["method"] == "micrometer":
            if len(angles) != 3 or any((a+120)%360 not in angles for a in angles):
                raise ValueError("micrometer worksheet requires three nominal marks 120° apart")
        elif len(angles) < 2:
            raise ValueError("optical worksheet requires at least two distinct nominal marks")
    return p


def source_types(method, field):
    if field == "tightness":
        return ("visual",)
    if method == "optical" and field == "thickness":
        return ("micrometer","optical")
    return (method,)


def template(p):
    result = []
    for s in p["samples"]:
        for a in s["angles"]:
            for f in METHODS[s["method"]]:
                result.append(dict(zip(COLUMNS, [p["batch"],s["head"],s["can"],a,f,"",
                    "%" if f == "tightness" else "mm",source_types(s["method"], f)[0],""])))
    return result


def csv_text(rows, fields, protect=False, numeric_columns=()):
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    w.writeheader()
    for row in rows:
        if protect:
            row = dict(row)
            for field, value in row.items():
                if field in numeric_columns or not isinstance(value, str):
                    continue
                if value.lstrip().startswith(("=", "+", "-", "@")):
                    row[field] = "'" + value
        w.writerow(row)
    return buf.getvalue()


def inspect(p, data):
    issues, readings, points = [], [], []
    def issue(kind, where, detail):
        issues.append(dict(kind=kind, where=where, detail=detail))
    slots = {(s["head"],s["can"],str(a),f): s["method"] for s in p["samples"]
             for a in s["angles"] for f in METHODS[s["method"]]}
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""),strict=True)
    if reader.fieldnames != COLUMNS:
        raise ValueError("CSV requires header: " + ",".join(COLUMNS))
    grouped = defaultdict(list)
    for row in reader:
        line = reader.line_num
        if None in row or None in row.values():
            raise ValueError(f"CSV row ending at line {line}: wrong column count")
        r = {**row, "line":line, "normalized":"", "normalized_unit":"", "status":"unassigned"}
        readings.append(r)
        key = tuple(row[k] for k in ("head","can","angle","field"))
        if row["batch"] != p["batch"] or key not in slots:
            issue("UNASSIGNED", f"line {line}", "unknown batch/head/can/mark or field outside planned method")
            continue
        grouped[key].append(r)

    accepted = {}
    for key,method in slots.items():
        rows = grouped[key]
        field = key[-1]
        label = "/".join(key)
        if len(rows) != 1:
            code = "DUPLICATE" if rows else "MISSING"
            issue(code,label,"row lines " + ", ".join(str(r["line"]) for r in rows) if rows else "no matching row")
            for r in rows:
                r["status"] = "duplicate"
            continue
        r = rows[0]
        if not r["value"].strip():
            r["status"] = "missing"
            issue("MISSING", label, f"line {r['line']}: value not entered")
            continue
        try:
            if r["source"] not in source_types(method,field) or not r["instrument"].strip():
                raise ValueError("source or instrument/observer ID invalid")
            val = asnum(r["value"])
            if field == "tightness":
                if r["unit"] != "%" or val > 100:
                    raise ValueError("tightness requires 0..100 % unwrinkled")
            else:
                if r["unit"] not in FACTOR:
                    raise ValueError("dimension requires mm, in or mil")
                if val == 0 and field != "optical_overlap":
                    raise ValueError("length must be positive for " + field)
                val *= FACTOR[r["unit"]]
        except ValueError as exc:
            issue("INVALID",label,f"line {r['line']}: {exc}")
            r["status"] = "invalid"
            continue
        r.update(normalized=fmt(val),normalized_unit="%" if field=="tightness" else "mm",status="accepted")
        accepted[key] = (val,r["line"])

    def compare(field,val,label):
        limit = p["limits"].get(field)
        if not limit:
            return
        factor = FACTOR.get(limit["unit"],D(1))
        for bound in ("min","max"):
            if bound in limit:
                threshold = asnum(limit[bound])*factor
                if (bound == "min" and val < threshold) or (bound == "max" and val > threshold):
                    issue("LIMIT",label,f"{field} {fmt(val)} {'%' if field=='tightness' else 'mm'}; {bound} {limit[bound]} {limit['unit']} [{p['spec_id']}]")
    plate = p["end_plate"]
    end_mm = asnum(plate["value"])*FACTOR[plate["unit"]]
    sample_minima = []
    records = {r["line"]: r for r in readings}
    def source(line):
        return f"line {line} [{records[line]['instrument']}]"

    for s in p["samples"]:
        can_points = []
        base = s["head"]+"/"+s["can"]
        if not s["visual"].strip():
            issue("VISUAL",base,"missing exterior observation")
        for a in s["angles"]:
            label = f"{base}/{a}"
            values = {f:accepted[(s["head"],s["can"],str(a),f)] for f in METHODS[s["method"]]
                      if (s["head"],s["can"],str(a),f) in accepted}
            for f,(val,line) in values.items():
                compare(f,val,label+f" line {line}")
            out = dict(head=s["head"],can=s["can"],angle=a,method=s["method"],
                       required=len(METHODS[s["method"]]),accepted=len(values),calculated_mm="",optical_mm="",basis="")
            if s["method"] == "micrometer" and all(f in values for f in ("body_hook","cover_hook","width")):
                bh,ch,w = [values[f] for f in ("body_hook","cover_hook","width")]
                value = bh[0]+ch[0]+end_mm-w[0]
                out.update(calculated_mm=fmt(value),basis=f"BH {source(bh[1])} + CH {source(ch[1])} + plate {plate['source']} - W {source(w[1])}")
                compare("calculated_overlap",value,label)
                if value < 0:
                    issue("GEOMETRY",label,"negative calculated overlap; review input dimensions")
            elif "optical_overlap" in values:
                value,line = values["optical_overlap"]
                out.update(optical_mm=fmt(value),basis=f"optical reading {source(line)}")
            can_points.append(out)
        points.extend(can_points)
        sample_minima.append(minimum_for_can(s,can_points))
    return dict(plan=p,points=points,sample_minima=sample_minima,issues=issues,readings=readings)


def minimum_for_can(sample, points):
    column = "calculated_mm" if sample["method"] == "micrometer" else "optical_mm"
    observed = [point for point in points if point[column] != ""]
    complete_marks = sum(point["accepted"] == point["required"] for point in points)
    row = dict(head=sample["head"], can=sample["can"], method=sample["method"],
               planned_marks=len(points), complete_marks=complete_marks, overlap_count=len(observed),
               overlap_coverage="missing", exterior_recorded=bool(sample["visual"].strip()),
               calculated_min_mm="", optical_min_mm="", minimum_sources="")
    if observed:
        minimum = min(D(point[column]) for point in observed)
        witnesses = [point for point in observed if D(point[column]) == minimum]
        out_column = "calculated_min_mm" if column == "calculated_mm" else "optical_min_mm"
        row[out_column] = fmt(minimum)
        row["overlap_coverage"] = "complete" if len(observed) == len(points) else "partial"
        row["minimum_sources"] = " | ".join(f"{p['angle']}° {p['basis']}" for p in witnesses)
    return row


def summary(report):
    p = report["plan"]
    lines = [f"TEARDOWN  {p['batch']}  •  {p['product']}  /  {p['end_code']}",
             f"Worksheet specification {p['spec_id']}   |   all overlap values in mm"]
    for s in p["samples"]:
        lines.extend(["", f"{s['head']} / {s['can']}  {s['method']}  {s['time']}  {s['operator']}",
                      f"Exterior: {s['visual'] or '[missing]'}   Action recorded: {s['action'] or '[none entered]'}"])
        for point in report["points"]:
            if point["can"] == s["can"]:
                lines.append(f"  {point['angle']:3}°   {point['accepted']}/{point['required']} fields   calculated {point['calculated_mm'] or '—'}   optical {point['optical_mm'] or '—'}   {point['basis']}")
    lines.extend(["", "MINIMUM OVER RECORDED MARKS  •  mm"])
    for m in report["sample_minima"]:
        lines.append(f"  {m['head']}/{m['can']}  calculated {m['calculated_min_mm'] or '—'}   optical {m['optical_min_mm'] or '—'}"
                     f"   overlap {m['overlap_count']}/{m['planned_marks']} ({m['overlap_coverage']})"
                     f"   all fields {m['complete_marks']}/{m['planned_marks']} marks"
                     f"   exterior {'recorded' if m['exterior_recorded'] else 'missing'}")
        if m["minimum_sources"]:
            lines.append("    " + m["minimum_sources"])
    lines.append(f"\nFOLLOW-UP  {len(report['issues'])} items")
    lines.extend(f"  {i['kind']}  {i['where']}  {i['detail']}" for i in report["issues"])
    return "\n".join(lines)+"\n"


def archive(path, results, plan_bytes, csv_bytes):
    blobs = {"plan.json":plan_bytes, "original.csv":csv_bytes,
             "report.json":json.dumps(results,ensure_ascii=False,indent=2),
             "worksheet.txt":summary(results)}
    # Only program-generated numeric strings bypass spreadsheet text escaping.
    tables = [
        ("points", list(results["points"][0]), ("calculated_mm", "optical_mm")),
        ("sample_minima", list(results["sample_minima"][0]), ("calculated_min_mm", "optical_min_mm")),
        ("readings", COLUMNS + ["line","normalized","normalized_unit","status"], ("normalized",)),
        ("issues", ["kind","where","detail"], ()),
    ]
    for key, columns, numeric_columns in tables:
        blobs[key+".csv"] = csv_text(results[key], columns, protect=True, numeric_columns=numeric_columns)
    blobs["inputs.sha256"] = "".join(f"{hashlib.sha256(blobs[name]).hexdigest()}  {name}\n" for name in ("plan.json","original.csv"))
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        name = tmp.name
    try:
        with zipfile.ZipFile(name,"w") as z:
            for key,value in blobs.items():
                z.writestr(zipfile.ZipInfo(key),value,compress_type=zipfile.ZIP_DEFLATED)
        os.link(name,path)
    finally:
        os.unlink(name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("template",help="print empty planned CSV to stdout").add_argument("plan",type=Path)
    review = sub.add_parser("inspect",help="audit entered CSV; return 1 for actionable findings")
    review.add_argument("plan",type=Path)
    review.add_argument("readings",type=Path)
    review.add_argument("--export",type=Path,help="create new worksheet ZIP")
    args = parser.parse_args()
    try:
        raw = args.plan.read_bytes()
        p = load_plan(raw)
        if args.command == "template":
            sys.stdout.write(csv_text(template(p),COLUMNS))
            return 0
        data = args.readings.read_bytes()
        results = inspect(p,data)
        if args.export:
            archive(args.export,results,raw,data)
        sys.stdout.write(summary(results))
        return int(bool(results["issues"]))
    except (OSError, UnicodeError, ValueError, TypeError, csv.Error) as exc:
        print(f"input/output error: {exc}",file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
