"""Single-race Portsmouth scoring. Internal time arithmetic is always rational."""
import csv
import io
import json
import re
from collections import defaultdict
from datetime import datetime, timedelta
from fractions import Fraction

import rulings

SCHEMAS = {"starts": ("group", "start"), "entries": ("sail", "boat", "group", "pn"),
           "finishes": ("sail", "finish", "laps", "status")}
PRECISIONS = {"1": 0, "0.1": 1, "0.01": 2, "0.001": 3}
CODES = {"RET", "DNS", "DNF", "DSQ", "OCS", "DNC"}
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,3})?Z")
PN = re.compile(r"[0-9]{1,6}(?:\.[0-9]{1,3})?")
LAPS = re.compile(r"[0-9]{1,4}")


def sheet(label, source):
    rows = csv.reader(io.StringIO(source.lstrip("\ufeff"), newline=""), strict=True)
    fields = SCHEMAS[label]
    try:
        if tuple(next(rows, [])) != fields:
            raise ValueError(f"{label}: expected CSV header {','.join(fields)}")
        result = []
        for number, cells in enumerate(rows, 1):
            if not cells:
                continue
            if len(cells) != len(fields):
                raise ValueError(f"{label} record {number}: expected {len(fields)} fields")
            row = dict(zip(fields, (v.strip() for v in cells)))
            if not row[fields[0]]:
                raise ValueError(f"{label} record {number}: empty {fields[0]}")
            result.append(dict(row, record=number))
        return result
    except csv.Error as exc:
        raise ValueError(f"{label}: invalid CSV near line {rows.line_num}: {exc}") from exc


def unique(rows, key, label):
    result = {}
    for row in rows:
        ident = row[key]
        if ident in result:
            raise ValueError(f"{label} record {row['record']}: duplicate {key} {ident!r}")
        result[ident] = row
    return result


def instant(value):
    if not STAMP.fullmatch(value):
        return None
    try:
        return datetime.fromisoformat(value[:-1])
    except ValueError:
        return None


def seconds_string(ticks, digits):
    if not digits:
        return str(ticks)
    whole, frac = divmod(ticks, 10**digits)
    return f"{whole}.{frac:0{digits}d}"


def score(sources, mode="average", precision="1", course_laps=3, decisions=None):
    history = rulings.validate([] if decisions is None else decisions)
    if mode not in ("ordinary", "average") or precision not in PRECISIONS:
        raise ValueError("Choose ordinary or average and a listed precision.")
    if type(course_laps) is not int or not 1 <= course_laps <= 9999:
        raise ValueError("Course laps must be an integer from 1 to 9999.")
    starts = unique(sheet("starts", sources["starts"]), "group", "starts")
    entries = unique(sheet("entries", sources["entries"]), "sail", "entries")
    observations = sheet("finishes", sources["finishes"])
    by_sail = defaultdict(list)
    timed = []
    for obs in observations:
        by_sail[obs["sail"]].append(obs)
        stamp = instant(obs["finish"])
        if obs["status"] == "FIN" and stamp is not None:
            timed.append((stamp, obs["record"], obs))
    previous, line = None, 0
    for index, (stamp, _, obs) in enumerate(sorted(timed), 1):
        if stamp != previous:
            line = index
        obs["line"] = line
        previous = stamp

    rows, eligible = [], []
    for sail in dict.fromkeys([*entries, *by_sail, *history]):
        entry = entries.get(sail, {})
        obs = by_sail[sail]
        events = history[sail]
        effective, fingerprint, ruling_state = rulings.apply(obs, events)
        start = starts.get(entry.get("group"), {}).get("start", "")
        row = dict(sail=sail, boat=entry.get("boat", ""), group=entry.get("group", ""),
                   pn=entry.get("pn", ""), start=start, observations=obs,
                   line=", ".join(map(str, sorted(o["line"] for o in obs if "line" in o))),
                   laps="", elapsed="", factor="", normalized="", exact="", corrected="",
                   place=None, tied=False, reason="", rulings=events, source_id=fingerprint,
                   ruling_state=ruling_state)
        rows.append(row)
        reasons = []
        if not entry:
            reasons.append("unregistered sail")
        elif entry["group"] not in starts:
            reasons.append("unknown start group")
        elif instant(start) is None:
            reasons.append("invalid start UTC")
        local_pn = row["pn"]
        if entry and not (PN.fullmatch(local_pn) and Fraction(local_pn) > 0):
            reasons.append("missing local PN" if not local_pn else "invalid local PN")
        if ruling_state == "stale":
            reasons.append("stale ruling; observations changed")
        elif len(effective) != 1:
            reasons.append("no observation" if not obs else f"{len(obs)} observations; reconcile")
        else:
            o = effective[0]
            row["laps"] = o["laps"]
            if o["status"] != "FIN":
                reasons.append(o["status"] if o["status"] in CODES else "unknown status")
            else:
                finish = instant(o["finish"])
                if finish is None:
                    reasons.append("invalid finish UTC")
                elif instant(start) is not None:
                    us = (finish - instant(start)) // timedelta(microseconds=1)
                    if us <= 0:
                        reasons.append("finish must follow start")
                    else:
                        row["elapsed"] = str(Fraction(us, 1_000_000))
                if not LAPS.fullmatch(o["laps"]) or int(o["laps"]) < 1:
                    reasons.append("invalid laps")
                elif mode == "ordinary" and int(o["laps"]) != course_laps:
                    reasons.append(f"course requires {course_laps} laps")
        row["reason"] = " / ".join(reasons)
        if not reasons:
            eligible.append(row)

    common = max((int(r["laps"]) for r in eligible), default=None) if mode == "average" else None
    digits = PRECISIONS[precision]
    for row in eligible:
        actual = int(row["laps"])
        factor = Fraction(common or actual, actual)
        normalized = Fraction(row["elapsed"]) * factor
        exact = normalized * 1000 / Fraction(row["pn"])
        ticks = int(exact * 10**digits + Fraction(1, 2))
        row.update(factor=str(factor), normalized=str(normalized), exact=str(exact),
                   corrected=seconds_string(ticks, digits), ticks=ticks)
    eligible.sort(key=lambda r: (r["ticks"], r["sail"]))
    previous = None
    for index, row in enumerate(eligible, 1):
        if row["ticks"] != previous:
            place = index
        row["place"] = place
        previous = row["ticks"]
    places = defaultdict(int)
    for row in eligible:
        places[row["place"]] += 1
    for row in eligible:
        row["tied"] = places[row["place"]] > 1
        del row["ticks"]
    return dict(mode=mode, precision=precision, course_laps=course_laps, common=common,
                scored=len(eligible), held=len(rows)-len(eligible),
                rows=eligible + [r for r in rows if r["reason"]])


def as_csv(result):
    stream = io.StringIO(newline="")
    fields = ("mode", "precision", "course_laps", "common", "place", "tied", "line", "sail",
              "boat", "group", "pn", "start", "laps", "elapsed", "factor", "normalized", "exact",
              "corrected", "reason", "observations", "source_id", "ruling_state", "rulings")
    writer = csv.DictWriter(stream, fields, lineterminator="\n")
    writer.writeheader()
    for row in result["rows"]:
        writer.writerow({**{k: result[k] for k in fields[:4]}, **row,
                         "observations": json.dumps(row["observations"], ensure_ascii=False),
                         "rulings": json.dumps(row["rulings"], ensure_ascii=False)})
    return stream.getvalue()


def as_text(result):
    policy = (f"average lap, common {result['common'] or '—'}" if result["mode"] == "average"
              else f"ordinary, course {result['course_laps']} laps")
    lines = ["YARDSTICK FINISH  |  PROVISIONAL", f"{policy} | half-up to {result['precision']} s",
             "Place   Sail          Boat                  Line       Corr. (s) / reason"]
    for row in result["rows"]:
        place = ("=" if row["tied"] else "") + str(row["place"] or "—")
        lines.append(f"{place:7} {row['sail']:13} {row['boat']:21} {row['line'] or '—':10} "
                     f"{row['corrected'] or row['reason']}")
    for row in result["rows"]:
        for index, event in enumerate(row["rulings"], 1):
            pick = f"record {event['selected']}" if event["selected"] is not None else "withdrawn"
            lines.append(f"Ruling {row['sail']} #{index}: {pick} | {event['officer']} | {event['reason']}"
                         f" | {event['recorded_at']} | source {event['source_id']} | current state {row['ruling_state']}")
    return "\n".join(lines) + "\n"
