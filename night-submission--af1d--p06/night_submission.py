"""Offline preflight of AAVSO Extended Format v1.2 photometry reports."""
import argparse
import json
import re
import sys
from collections import Counter
from contextlib import nullcontext
from datetime import datetime
from decimal import Decimal
from pathlib import Path

FIELDS = ("STARID", "DATE", "MAGNITUDE", "MAGERR", "FILTER", "TRANS", "MTYPE",
          "CNAME", "CMAG", "KNAME", "KMAG", "AIRMASS", "GROUP", "CHART", "NOTES")
REQUIRED = ("TYPE", "OBSCODE", "SOFTWARE", "DELIM", "DATE", "OBSTYPE")
ENUMS = {"TYPE": {"EXTENDED"}, "OBSTYPE": {"CCD", "DSLR", "PEP"},
         "DATE": {"JD", "HJD", "EXCEL"}}
FILTERS = set("U B V R I J H K TG TB TR CV CR SZ SU SG SR SI STU STV STB STY STHBW STHBN MA MB MI ZS Y HA HAC O".split())
WIDTHS = {"STARID": 30, "MAGNITUDE": 8, "MAGERR": 6, "CNAME": 20, "CMAG": 8,
          "KNAME": 20, "KMAG": 8, "GROUP": 5, "CHART": 20}
NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")
EXCEL = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4}) (\d{1,2}):(\d{2}):(\d{2})(?: ([ap])\.?m\.?)?", re.I)


def delimiter(value):
    if value.upper() == "TAB":
        return "\t"
    if value.upper() == "COMMA":
        return ","
    if len(value) in {2, 3} and value.isascii() and value.isdigit():
        code = int(value)
        if 32 <= code <= 126:
            value = chr(code)
    if len(value) == 1 and 33 <= ord(value) <= 126 and value not in "#|":
        return value
    return None


def valid_date(value, mode):
    if mode in {"JD", "HJD"}:
        return (len(value) <= 16 and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value)
                and float(value) > 0)
    match = EXCEL.fullmatch(value)
    if not match:
        return False
    month, day, year, hour, minute, second = map(int, match.groups()[:6])
    suffix = match[7]
    if suffix:
        if not 1 <= hour <= 12:
            return False
        hour = hour % 12 + (12 if suffix.lower() == "p" else 0)
    try:
        datetime(year, month, day, hour, minute, second)
    except ValueError:
        return False
    return True


class Audit:
    def __init__(self, source, observation_index=None):
        self.observation_index = observation_index
        self.source = source
        self.state = {}
        self.seen = set()
        self.diagnostics = []
        self.counts = dict(rows=0, accepted=0, rejected=0, detections=0, limits=0, warnings=0, errors=0)
        self.groups = Counter()
        self.line = 0

    def issue(self, field, code, evidence, message, *, warning=False):
        self.counts["warnings" if warning else "errors"] += 1
        self.diagnostics.append(dict(line=self.line, field=field, code=code,
                                     severity="warning" if warning else "error",
                                     evidence=evidence, message=message))

    def parameter(self, key, value):
        if self.counts["rows"] and key not in {"DATE", "OBSCODE"}:
            self.issue(key, "locked-header", value, "Only DATE and OBSCODE can change after the first observation.")
            return
        self.seen.add(key)
        self.state.pop(key, None)
        if not value or value != value.strip() or not value.isascii() or not value.isprintable():
            self.issue(key, "header-value", value, "Supply a printable value without surrounding whitespace.")
            return
        if key == "DELIM":
            symbol = delimiter(value)
            if symbol is None:
                self.issue(key, "delimiter", value, "Use a printable ASCII delimiter except space, # or |, or use tab.")
                return
            self.state[key] = symbol
        elif key in ENUMS and value.upper() not in ENUMS[key]:
            self.issue(key, "header-enum", value, "Use " + ", ".join(sorted(ENUMS[key])) + ".")
        elif key == "SOFTWARE" and len(value) > 255:
            self.issue(key, "header-length", value, "Limit the software description to 255 characters.")
        else:
            self.state[key] = value.upper() if key != "SOFTWARE" else value

    def initial_headers(self):
        for key in REQUIRED:
            if key in self.seen:
                continue
            if key == "OBSTYPE":
                self.state[key] = "CCD"
                self.issue(key, "default-ccd", None, "Assuming CCD. Set OBSTYPE explicitly if needed.", warning=True)
            else:
                self.issue(key, "missing-header", None, f"Add #{key}= before the first observation.")

    def fields(self, row):
        for key, value in row.items():
            if not value or value != value.strip():
                self.issue(key, "field-text", value, "Remove surrounding whitespace. Use na for a missing optional field.")
            if key in WIDTHS and len(value) > WIDTHS[key]:
                self.issue(key, "field-length", value, f"Limit {key} to {WIDTHS[key]} characters.")
        if row["STARID"].upper() == "NA":
            self.issue("STARID", "star-id", row["STARID"], "Supply one target identifier.")
        mode = self.state.get("DATE")
        if mode and not valid_date(row["DATE"], mode):
            example = "12/31/2007 12:59:59 a.m." if mode == "EXCEL" else "2460463.52107"
            self.issue("DATE", "date-value", row["DATE"], f"Use a valid {mode} observation midpoint such as {example}.")
        mag = row["MAGNITUDE"].removeprefix("<")
        if not NUMBER.fullmatch(mag) or "." not in mag:
            self.issue("MAGNITUDE", "magnitude", row["MAGNITUDE"],
                       "Include a decimal point, e.g. 11.2 or <15.8 for a fainter-than limit.")
        for key in ("MAGERR", "CMAG", "KMAG", "AIRMASS"):
            value = row[key]
            if value.upper() == "NA":
                continue
            if not NUMBER.fullmatch(value):
                self.issue(key, "number", value, "Supply a decimal number or na.")
            elif key == "MAGERR" and value.startswith("-") and any(c in "123456789" for c in value):
                self.issue(key, "uncertainty", value, "Supply a nonnegative uncertainty or na.")
            elif key == "AIRMASS":
                if len(value) > 7:
                    self.issue(key, "airmass-width", value, "WebObs may truncate airmass after seven characters.", warning=True)
                if value.startswith("-") or not any(c in "123456789" for c in value):
                    self.issue(key, "airmass-value", value, "Check the nonpositive airmass or use na if unavailable.", warning=True)
        if row["GROUP"].upper() != "NA" and not re.fullmatch(r"[0-9]+", row["GROUP"]):
            self.issue("GROUP", "group-id", row["GROUP"], "Use an integer group identifier or na.")
        filt, trans, mtype = (row[k].upper() for k in ("FILTER", "TRANS", "MTYPE"))
        notes_missing = row["NOTES"].upper() in {"", "NA"}
        if filt not in FILTERS:
            self.issue("FILTER", "filter", row["FILTER"], "Use a filter code from the v1.2 table.")
        elif filt == "O" and notes_missing:
            self.issue("NOTES", "other-filter", row["NOTES"], "Describe the other filter in NOTES.")
        if filt == "O":
            self.issue("FILTER", "webobs-other-filter", row["FILTER"],
                       "The published v1.2 table flags Other as unavailable in WebObs. Confirm before upload.",
                       warning=True)
        if trans not in {"YES", "NO"}:
            self.issue("TRANS", "transformed", row["TRANS"], "Specify YES or NO.")
        elif trans == "YES" and notes_missing:
            self.issue("NOTES", "transform-method", row["NOTES"], "Document the transformation method in NOTES.", warning=True)
        if mtype not in {"STD", "DIF", "ABS"}:
            self.issue("MTYPE", "magnitude-type", row["MTYPE"], "Use STD, DIF, or legacy ABS.")
        cname, kname, cmag, kmag = (row[k].upper() for k in ("CNAME", "KNAME", "CMAG", "KMAG"))
        if mtype == "DIF" and cname == "NA":
            self.issue("CNAME", "dif-comparison", row["CNAME"], "Identify the comparison star for a differential magnitude.")
        if cname == "ENSEMBLE":
            if cmag != "NA":
                self.issue("CMAG", "ensemble-magnitude", row["CMAG"], "Set CMAG to na for an ensemble solution.")
            if kname == "NA":
                self.issue("KNAME", "ensemble-check", row["KNAME"], "Identify the independently measured check star.")
            elif kmag == "NA":
                self.issue("KMAG", "ensemble-check-mag", row["KMAG"], "Supply the calculated magnitude of the check star.")
        for name, magnitude in (("CNAME", "CMAG"), ("KNAME", "KMAG")):
            if row[name].upper() == "NA" and row[magnitude].upper() != "NA":
                self.issue(name, "unnamed-reference", row[magnitude], f"Identify the star measured in {magnitude}.")

    def observation(self, line):
        if not self.counts["rows"]:
            self.initial_headers()
        self.counts["rows"] += 1
        previous_errors = self.counts["errors"]
        missing = [key for key in REQUIRED if key not in self.state]
        if missing:
            self.issue("ROW", "header-context", ", ".join(missing),
                       "This row lacks valid active headers. Correct the indicated parameter(s).")
        symbol = self.state.get("DELIM")
        if symbol is not None:
            values = line.split(symbol)
            if len(values) != len(FIELDS):
                self.issue("ROW", "field-count", line, f"Found {len(values)} fields, expected 15. Check the separator and notes.")
            else:
                row = dict(zip(FIELDS, values))
                self.fields(row)
                if self.counts["errors"] == previous_errors and not missing:
                    kind = "limits" if row["MAGNITUDE"].startswith("<") else "detections"
                    if self.observation_index is not None:
                        date_mode = self.state["DATE"]
                        stamp = Decimal(row["DATE"]) if date_mode in {"JD", "HJD"} else row["DATE"]
                        key = (self.state["OBSCODE"], row["STARID"].upper(), date_mode,
                               stamp, row["FILTER"].upper())
                        previous = self.observation_index.get(key)
                        if previous is None:
                            self.observation_index[key] = (self.source, self.line, tuple(values))
                        else:
                            path, line_number, first = previous
                            code = "repeated-observation" if tuple(values) == first else "overlapping-observation"
                            self.issue("ROW", code, row["STARID"],
                                       f"Same observer, target, date and filter on {path}:{line_number}. "
                                       "Compare the two records before uploading.", warning=True)
                    self.groups[self.state["OBSCODE"], self.state["DATE"], row["FILTER"].upper(), kind] += 1
                    self.counts["accepted"] += 1
                    self.counts[kind] += 1
                    return
        self.counts["rejected"] += 1

    def scan(self, stream):
        for self.line, raw in enumerate(stream, 1):
            line = raw.rstrip("\r\n")
            if not line:
                self.issue("ROW", "blank-line", "", "Remove the blank line or put # at its start.")
                continue
            if line.startswith("#"):
                key, eq, value = line[1:].partition("=")
                if eq and key.upper() in REQUIRED:
                    self.parameter(key.upper(), value)
                    continue
            if any(not (ch == "\t" or " " <= ch <= "~") for ch in line):
                self.issue("ROW", "ascii", line, "Use printable ASCII text and tab delimiters.")
                if not line.startswith("#"):
                    if not self.counts["rows"]:
                        self.initial_headers()
                    self.counts["rows"] += 1
                    self.counts["rejected"] += 1
                continue
            if not line.startswith("#"):
                self.observation(line)
        if not self.counts["rows"]:
            self.initial_headers()
            self.issue("ROW", "no-observations", None, "Include at least one observation.")
        groups = []
        for obs, date, band in sorted({key[:3] for key in self.groups}):
            groups.append(dict(observer=obs, date_format=date, filter=band,
                               detections=self.groups[obs, date, band, "detections"],
                               limits=self.groups[obs, date, band, "limits"]))
        return dict(file=self.source, counts=self.counts, groups=groups, diagnostics=self.diagnostics)


def print_report(report):
    counts = report["counts"]
    print(f"{report['file']}   {counts['accepted']}/{counts['rows']} rows accepted locally"
          f"   {counts['errors']} errors   {counts['warnings']} warnings")
    for group in report["groups"]:
        print("  {observer}  {date_format}  {filter}   {detections} detections   {limits} limits".format(**group))
    for d in report["diagnostics"]:
        evidence = f"  value={ascii(d['evidence'])}" if d["evidence"] is not None else ""
        print(f"{report['file']}:{d['line']}  {d['severity']} [{d['code']}] {d['field']}  {d['message']}{evidence}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", metavar="FILE", help="input report(s), or - for standard input")
    parser.add_argument("--json", action="store_true", help="emit a structured JSON report")
    parser.add_argument("--warnings-as-errors", action="store_true",
                        help="return exit status 1 for warnings as well as errors")
    parser.add_argument("--check-overlap", action="store_true",
                        help="flag repeated observer/target/date/filter keys across accepted rows of all files")
    args = parser.parse_args(argv)
    observation_index = {} if args.check_overlap else None
    if args.files.count("-") > 1:
        parser.error("standard input can be read only once")
    reports, io_errors = [], []
    for filename in args.files:
        try:
            # Preserve malformed bytes for location-aware ASCII diagnostics.
            handle = nullcontext(sys.stdin) if filename == "-" else open(
                filename, encoding="ascii", errors="surrogateescape", newline=None)
            with handle as stream:
                audit = Audit(filename, observation_index)
                if filename != "-" and Path(filename).suffix.lower() not in {".txt", ".csv", ".tsv"}:
                    audit.issue("FILE", "extension", Path(filename).suffix, "Use .txt, .csv or .tsv for uploading.")
                reports.append(audit.scan(stream))
        except (OSError, UnicodeError) as exc:
            io_errors.append(dict(file=filename, message=str(exc)))
    if args.json:
        print(json.dumps(dict(format_version=1, reports=reports, io_errors=io_errors), indent=2))
    else:
        for report in reports:
            print_report(report)
        for error in io_errors:
            print(f"{error['file']}: {error['message']}", file=sys.stderr)
    if io_errors:
        return 2
    return int(any(r["counts"]["errors"] or (args.warnings_as_errors and r["counts"]["warnings"]) for r in reports))


if __name__ == "__main__":
    raise SystemExit(main())
