"""CSV and column mapping contract. Keep bibs and control codes as strings."""
import csv
import json
import re
from pathlib import Path

from scoring import rank_by_course, reconcile

FIELDS = {
    "courses": ("course", "controls"),
    "runners": ("bib", "name", "course", "start", "finish"),
    "punches": ("bib", "position", "code", "time"),
    "corrections": ("bib", "course", "reason"),
}


def mapping_from(path):
    if path is None:
        return {}
    with path.open(encoding="utf-8-sig") as f:
        mapping = json.load(f)
    if not isinstance(mapping, dict) or set(mapping) - FIELDS.keys():
        raise ValueError(f"{path}: expected column mapping by table")
    for table, names in mapping.items():
        if not isinstance(names, dict) or set(names) - set(FIELDS[table]):
            raise ValueError(f"{path}: unknown field for {table}")
        if any(not isinstance(v,str) or not v.strip() for v in names.values()):
            raise ValueError(f"{path}: expected header names for {table}")
    return mapping


def rows(path, table, mapping):
    names = {field: mapping.get(table, {}).get(field, field) for field in FIELDS[table]}
    if len(set(names.values())) != len(names):
        raise ValueError(f"{path}: two fields map to the same header")
    with path.open(newline="",encoding="utf-8-sig") as source:
        reader = csv.reader(source,strict=True)
        headers = next(reader, [])
        if len(set(headers)) != len(headers):
            raise ValueError(f"{path}: duplicate header")
        missing = set(names.values()) - set(headers)
        if missing:
            raise ValueError(f"{path}: missing columns {', '.join(sorted(missing))}")
        indices = {f:headers.index(h) for f,h in names.items()}
        for data in reader:
            if not data:
                continue
            line = reader.line_num
            if len(data) != len(headers):
                raise ValueError(f"{path}:{line}: expected {len(headers)} columns, found {len(data)}")
            record = {f:data[i].strip() for f,i in indices.items()}
            for f in FIELDS[table]:
                if f not in {"start","finish","time"} and not record[f]:
                    raise ValueError(f"{path}:{line}: empty {f}")
            yield line, record


def stamp(value, location):
    if not value:
        return None
    if re.fullmatch(r"[0-9]{1,9}",value):
        return int(value)
    if re.fullmatch(r"[0-9]{1,3}:[0-5][0-9]:[0-5][0-9]",value):
        hours, minutes, seconds = map(int,value.split(":"))
        return 3600*hours + 60*minutes + seconds
    raise ValueError(f"{location}: invalid time {value!r}; use whole seconds or H:MM:SS")


def load_event(directory: Path, map_path=None, corrections=None):
    mapping = mapping_from(map_path)
    courses, runners, punches = {}, {}, {}
    for line, r in rows(directory/"courses.csv", "courses", mapping):
        key = r["course"]
        controls = r["controls"].split()
        if key in courses or len(controls) > 256:
            raise ValueError(f"courses.csv:{line}: duplicate course or more than 256 controls: {key}")
        courses[key] = controls
    if not courses:
        raise ValueError("courses.csv: no courses")
    for line, r in rows(directory/"runners.csv", "runners", mapping):
        bib, course = r["bib"], r["course"]
        if bib in runners or course not in courses:
            raise ValueError(f"runners.csv:{line}: duplicate bib {bib} or unknown course {course}")
        runners[bib] = {**r, "registered_course":course,"reason":"",
                        "start":stamp(r["start"],f"runners.csv:{line} start"),
                        "finish":stamp(r["finish"],f"runners.csv:{line} finish")}
        punches[bib] = {}
    if not runners:
        raise ValueError("runners.csv: no entrants")
    for line,r in rows(directory/"punches.csv", "punches", mapping):
        bib = r["bib"]
        if bib not in runners:
            raise ValueError(f"punches.csv:{line}: unknown bib {bib}")
        if not re.fullmatch(r"[0-9]{1,9}",r["position"]) or int(r["position"]) < 1:
            raise ValueError(f"punches.csv:{line}: expected positive raw position")
        pos = int(r["position"])
        if pos in punches[bib] or len(punches[bib]) >= 512:
            raise ValueError(f"punches.csv:{line}: duplicate position {pos} or more than 512 records for {bib}")
        punches[bib][pos] = dict(code=r["code"],time=stamp(r["time"],f"punches.csv:{line}"),
                                 position=pos,source_row=line)
    if corrections:
        for line,r in rows(corrections,"corrections",mapping):
            bib, course = r["bib"], r["course"]
            if bib not in runners or course not in courses or runners[bib]["reason"]:
                raise ValueError(f"{corrections}:{line}: unknown bib/course or repeated correction: {bib}, {course}")
            runners[bib].update(course=course,reason=r["reason"])
    records = [reconcile(r,courses[r["course"]],[p for _,p in sorted(punches[bib].items())])
               for bib,r in runners.items()]
    rank_by_course(records)
    return records
