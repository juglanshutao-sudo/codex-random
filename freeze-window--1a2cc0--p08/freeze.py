"""Audit historical air freeze dates and a planting window for one northern station."""
import argparse
import calendar
import csv
import os
import tempfile
from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from report import calendar_svg, evidence_page, year_evidence

DAY = timedelta(days=1)


@dataclass(frozen=True)
class Reading:
    value: Decimal | None
    flag: str = ""
    quality: str = "valid"


def numeric(raw):
    value = Decimal(raw)
    if not value.is_finite():
        raise ValueError(f"non-finite temperature: {raw}")
    return value


def csv_records(stream):
    reader = csv.DictReader(stream, strict=True)
    fields = reader.fieldnames or []
    if not {"station", "date", "tmin_c", "qflag"}.issubset(fields) or len(set(fields)) != len(fields):
        raise ValueError("CSV needs unique station,date,tmin_c,qflag fields")
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f"row {reader.line_num}: inconsistent column count")
        stamp = row["date"].strip()
        day = date.fromisoformat(stamp)
        if day.isoformat() != stamp:
            raise ValueError(f"row {reader.line_num}: expected YYYY-MM-DD")
        raw = row["tmin_c"].strip()
        value = None if raw in ("", "-9999") else numeric(raw)
        flag = row["qflag"].strip()
        # A normalized daily export materializes absent dates. Preserve that
        # distinction when someone recalculates directly from the export.
        absent = ({"quality","day_state","in_window"}.issubset(fields)
                  and row["quality"] == "missing_row" and value is None and not flag)
        yield row["station"].strip(), day, value, flag, absent


def dly_records(stream):
    for number, line in enumerate(stream, 1):
        raw = line.rstrip("\r\n")
        if len(raw) != 269:
            raise ValueError(f"DLY row {number}: expected 269 characters, got {len(raw)}")
        if raw[17:21] != "TMIN":
            continue
        year, month = int(raw[11:15]), int(raw[15:17])
        for i in range(calendar.monthrange(year, month)[1]):
            slot = raw[21 + 8*i : 29 + 8*i]
            value = int(slot[:5])
            yield (raw[:11].strip(), date(year,month,i+1),
                   None if value == -9999 else Decimal(value).scaleb(-1), slot[6].strip(), False)


def load(path, first, last):
    suffix = path.suffix.lower()
    if suffix not in (".csv", ".dly"):
        raise ValueError("choose a .dly or .csv input file")
    records = {}
    sites = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for site, day, value, flag, absent in (dly_records(stream) if suffix == ".dly" else csv_records(stream)):
            if (first and day.year < first) or (last and day.year > last):
                continue
            if not site:
                raise ValueError(f"{day}: empty station")
            sites.add(site)
            if len(sites) > 1:
                raise ValueError("input must contain a single station")
            if day in records:
                raise ValueError(f"duplicate station/date: {site} {day}")
            quality = "missing_row" if absent else "flagged" if flag else "missing_value" if value is None else "valid"
            records[day] = Reading(value, flag, quality)
    if not records:
        raise ValueError("no daily TMIN rows in selected years")
    return sites.pop(), records


def month_day(text):
    try:
        parsed = date.fromisoformat("2000-" + text)
        if parsed.isoformat()[5:] != text:
            raise ValueError
        return parsed.month, parsed.day
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected MM-DD, got {text!r}")


def edge(period, states, *, spring):
    # Search outward from summer. Only a gap on the summer side of an
    # observed freeze can obscure the exact boundary.
    scan = list(reversed(period)) if spring else period
    observed = next((d for d in scan if states[d] == "freeze"), None)
    for day in scan:
        if states[day] == "freeze":
            return "confirmed", observed
        if states[day] == "unknown":
            return "unknown", observed
    return "none", None


def analyze(year, records, threshold, start_md, end_md):
    dates = [date(year,1,1) + i*DAY for i in range(365+calendar.isleap(year))]
    values = {d:records.get(d, Reading(None, quality="missing_row")) for d in dates}
    states = {d:("unknown" if r.quality != "valid" else "freeze" if r.value <= threshold else "warm")
              for d,r in values.items()}
    spring, last = edge([d for d in dates if d.month <= 7], states, spring=True)
    autumn, first = edge([d for d in dates if d.month >= 8], states, spring=False)
    span = None
    if "unknown" not in (spring,autumn):
        before = last.toordinal() if last else dates[0].toordinal() - 1
        after = first.toordinal() if first else dates[-1].toordinal() + 1
        span = after - before - 1
    try:
        start, end = date(year,*start_md), date(year,*end_md)
        window = [d for d in dates if start <= d <= end]
    except ValueError:  # Feb 29 endpoint in a common year.
        window = []
    counts = Counter(states[d] for d in window)
    frozen = [d for d in window if states[d] == "freeze"]
    gaps = [d for d in window if states[d] == "unknown"]
    if frozen:
        result, reason = "freeze", "observed_freeze"
    elif not window:
        result, reason = "not_applicable", "invalid_leap_endpoint"
    elif gaps:
        result, reason = "unknown", "coverage_gap"
    else:
        result, reason = "clear", "complete_and_warm"
    row = dict(year=year, calendar_days=len(dates), valid_days=sum(r.quality=="valid" for r in values.values()),
               spring_status=spring, observed_last_spring=last, autumn_status=autumn, observed_first_autumn=first,
               freeze_free_days=span, window_status=result, reason=reason, window_days=len(window),
               window_warm=counts["warm"], window_freezes=len(frozen), window_unknown=len(gaps),
               first_window_freeze=frozen[0] if frozen else None, first_window_gap=gaps[0] if gaps else None)
    window_set = set(window)
    audit = [dict(date=d,tmin_c=r.value,qflag=r.flag,quality=r.quality,day_state=states[d],
                  in_window=int(d in window_set)) for d,r in values.items()]
    return row,audit


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def run(args):
    if args.start > args.end:
        raise ValueError("planting window must start and end in order within one calendar year")
    if any(y is not None and not 1 <= y <= 9999 for y in (args.from_year,args.to_year)):
        raise ValueError("years must be in 1..9999")
    if args.from_year and args.to_year and args.from_year > args.to_year:
        raise ValueError("from-year must be on or before to-year")
    threshold = numeric(args.threshold)
    station, records = load(args.input,args.from_year,args.to_year)
    lower,upper = args.from_year or min(records).year, args.to_year or max(records).year
    dest = args.output
    if dest.exists():
        raise ValueError(f"output already exists: {dest}")
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".freeze-") as temp:
        stage = Path(temp)/"result"
        stage.mkdir()
        rows = []
        chapters = []
        with (stage/"daily.csv").open("w",encoding="utf-8",newline="") as daily:
            writer = None
            for year in range(lower,upper+1):
                row,audit = analyze(year,records,threshold,args.start,args.end)
                rows.append(row)
                chapters.append(year_evidence(row,audit))
                if writer is None:
                    writer = csv.DictWriter(daily,fieldnames=["station", *audit[0]])
                    writer.writeheader()
                writer.writerows(dict(station=station, **entry) for entry in audit)
        counts = Counter(r["window_status"] for r in rows)
        decided = counts["clear"] + counts["freeze"]
        eligible = decided + counts["unknown"]
        summary = dict(station=station,threshold_c=str(threshold),from_year=lower,to_year=upper,
                       start_md="%02d-%02d"%args.start,end_md="%02d-%02d"%args.end,
                       years=len(rows),clear=counts["clear"],freeze=counts["freeze"],unknown=counts["unknown"],
                       not_applicable=counts["not_applicable"],applicable=eligible,decided=decided,clear_fraction_decided=counts["clear"]/decided if decided else None,
                       clear_fraction_min_applicable=counts["clear"]/eligible if eligible else None,
                       clear_fraction_max_applicable=(counts["clear"]+counts["unknown"])/eligible if eligible else None)
        write_csv(stage/"years.csv",rows)
        write_csv(stage/"summary.csv",[summary])
        (stage/"calendar.svg").write_text(calendar_svg(station,rows,summary),encoding="utf-8")
        (stage/"evidence.html").write_text(evidence_page(summary,chapters),encoding="utf-8")
        os.rename(stage,dest)
    print(f'{station}: {counts["clear"]} clear / {decided} decided; {counts["freeze"]} froze, {counts["unknown"]} unknown, {counts["not_applicable"]} not applicable. {dest}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path,help="single-station GHCN .dly or normalized .csv")
    parser.add_argument("output",type=Path,help="new folder for results")
    parser.add_argument("--threshold",default="0",help="inclusive freeze threshold in Celsius, default 0")
    parser.add_argument("--start",type=month_day,default=(5,15),help="inclusive planting date MM-DD")
    parser.add_argument("--end",type=month_day,default=(10,1),help="inclusive harvest date MM-DD")
    parser.add_argument("--from-year",type=int)
    parser.add_argument("--to-year",type=int)
    args = parser.parse_args()
    try:
        run(args)
    except (ValueError, InvalidOperation, OSError, csv.Error) as ex:
        parser.exit(2,f"freeze: {ex}\n")


if __name__ == "__main__":
    main()
