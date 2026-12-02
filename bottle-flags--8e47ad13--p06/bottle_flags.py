#!/usr/bin/env python3
"""Trace individual WHP Exchange bottle cells and summarize them by station."""
import argparse
import csv
import hashlib
import json
import re
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

REGISTRY = json.loads(Path(__file__).with_name("parameter_flags.json").read_text())
KEYS = ("EXPOCODE", "STNNBR", "CASTNO", "SAMPNO")
CONTEXT = set(KEYS) | {"SECT_ID", "DATE", "TIME", "LATITUDE", "LONGITUDE", "DEPTH",
                       "BTL_DATE", "BTL_TIME", "BTL_LAT", "BTL_LON"}
MEANINGS = {
    "bottle": ("information_unavailable", "no_problem", "leaking", "trip_failure",
               "not_reported", "gerard_niskin_discrepancy", "unknown_bottle_problem",
               "pair_trip_failure", "no_samples_drawn"),
    "ctd": ("uncalibrated", "acceptable", "questionable", "bad", "not_reported",
            "interpolated_over_2_dbar", "despiked", "unused_ctd_code", "not_sampled"),
    "discrete": ("analysis_pending", "acceptable", "questionable", "bad", "not_reported",
                 "replicate_mean", "manual_peak", "irregular_peak_integration", "not_drawn"),
}
FIELDS = ("line", "value_column", "flag_column", "expo", "station", "cast", "sample",
          "bottle", "parameter", "unit", "family", "raw", "state", "flag", "meaning")
LEGACY = re.compile(r"-999\.0+\Z")


class FormatError(ValueError):
    pass


def fields(line):
    return [field.strip() for field in line.split(",")]


def schema(names, units, header_line):
    if len(names) != len(units):
        raise FormatError(f"line {header_line + 1}: expected {len(names)} unit fields, got {len(units)}")
    if "" in names or len(set(names)) != len(names):
        raise FormatError(f"line {header_line}: empty or repeated parameter name")
    index = {name: col for col, name in enumerate(names)}
    absent = set(KEYS) - set(names)
    if absent:
        raise FormatError(f"line {header_line}: missing sample key {', '.join(sorted(absent))}")
    for label, col in index.items():
        if re.search(r"_FLAG_[IU]$", label):
            raise FormatError(f"line {header_line}: unsupported non-WOCE flag system {label}")
        if label.endswith("_FLAG_W"):
            if label[:-7] not in index:
                raise FormatError(f"line {header_line}: orphan flag {label}")
            if units[col]:
                raise FormatError(f"line {header_line + 1}: {label} must have an empty unit")
    parameters = []
    for label, col in index.items():
        if label.endswith("_FLAG_W") or label in CONTEXT:
            continue
        base = re.sub(r"_ALT_\d+$", "", label)
        family = REGISTRY.get(base, {}).get(units[col], "unknown")
        parameters.append((label, col, index.get(label + "_FLAG_W"), units[col], family))
    return index, parameters


def explain(flag, family, has_flag):
    if not has_flag:
        return "no_flag_column"
    if not flag or flag == "-999":
        return "missing_flag"
    if not re.fullmatch(r"[1-9]", flag):
        return "unrecognized_flag"
    if family == "unknown":
        return "unknown_parameter_or_unit"
    return MEANINGS[family][int(flag) - 1]


def read_cells(source, options):
    """Validate the entire file, including rows outside the selected stations."""
    first = source.readline().rstrip("\r\n")
    if first.split(",", 1)[0] != "BOTTLE":
        raise FormatError("line 1: expected a WHP Exchange BOTTLE file")
    lines = enumerate(source, 2)
    for number, line in lines:
        if not line.startswith("#"):
            break
    else:
        raise FormatError("missing parameter and unit lines")
    names = fields(line)
    unit_number, unit_line = next(lines, (0, ""))
    if not unit_number:
        raise FormatError("missing unit line")
    index, parameters = schema(names, fields(unit_line), number)
    requested = set(options.parameter or ())
    unknown = requested - {p[0] for p in parameters}
    if unknown:
        raise FormatError(f"requested parameter absent from data columns: {', '.join(sorted(unknown))}")
    selected = [p for p in parameters if not requested or p[0] in requested]
    keys = [index[key] for key in KEYS]
    seen = {}
    for number, line in lines:
        if line.strip() == "END_DATA":
            return
        values = fields(line)
        if len(values) != len(names):
            raise FormatError(f"line {number}: expected {len(names)} fields, got {len(values)}")
        key = tuple(values[i] for i in keys)
        if any(value in ("", "-999") for value in key):
            raise FormatError(f"line {number}: missing closure identifier in {key}")
        expo, station, cast, sample = key
        if not re.fullmatch(r"[+-]?[0-9]+", cast):
            raise FormatError(f"line {number}: CASTNO must be an integer, got {cast!r}")
        identity = (expo, station, int(cast), sample)
        if identity in seen:
            raise FormatError(f"line {number}: duplicate closure {key}, first seen on line {seen[identity]}")
        seen[identity] = number
        if options.station and station not in options.station:
            continue
        bottle = values[index["BTLNBR"]] if "BTLNBR" in index else ""
        for label, col, flag_col, unit, family in selected:
            raw = values[col]
            flag = values[flag_col] if flag_col is not None else ""
            if options.flag and flag not in options.flag:
                continue
            state = "present"
            if raw == "-999":
                state = "missing"
            elif not raw:
                state = "blank"
            elif options.legacy_fill and LEGACY.fullmatch(raw):
                state = "legacy_missing"
            yield dict(line=number, value_column=col + 1,
                       flag_column=flag_col + 1 if flag_col is not None else "",
                       expo=expo, station=station, cast=cast, sample=sample, bottle=bottle,
                       parameter=label, unit=unit, family=family, raw=raw, state=state,
                       flag=flag, meaning=explain(flag, family, flag_col is not None))
    raise FormatError("missing END_DATA marker")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(required=True, dest="action")
    summary = subs.add_parser("summary", help="station and parameter counts")
    summary.add_argument("--json", action="store_true", help="include source identity in a JSON report")
    cells = subs.add_parser("cells", help="CSV with physical line, columns and closure identity")
    cross = subs.add_parser("cross", help="cross-tabulate fill state and flag with a source witness for every combination")
    for sub in (summary, cells, cross):
        sub.add_argument("input", type=Path, help="local _hy1.csv file")
        sub.add_argument("--station", action="append", help="exact STNNBR, repeatable")
        sub.add_argument("--parameter", action="append", help="exact WHP name, repeatable")
        sub.add_argument("--flag", action="append", help="raw WOCE flag, repeatable")
        sub.add_argument("--legacy-fill", action="store_true", help="treat -999.0 and decimal-zero variants as fill")
    options = parser.parse_args()
    try:
        with options.input.open(encoding="utf-8", newline="") as source, tempfile.SpooledTemporaryFile(
            mode="w+", max_size=1024 * 1024, encoding="utf-8", newline=""
        ) as staged:
            writer = csv.DictWriter(staged, FIELDS, lineterminator="\n")
            groups = {}
            combinations = {}
            count = 0
            if options.action == "cells":
                writer.writeheader()
            for cell in read_cells(source, options):
                count += 1
                if options.action == "cells":
                    writer.writerow(cell)
                    continue
                key = tuple(cell[k] for k in ("expo", "station", "parameter", "unit", "family"))
                if options.action == "cross":
                    signature = key + (cell["state"], cell["flag"], cell["meaning"])
                    if signature not in combinations:
                        combinations[signature] = [0, cell]
                    combinations[signature][0] += 1
                    continue
                if key not in groups:
                    groups[key] = (Counter(), Counter())
                states, flags = groups[key]
                states[cell["state"]] += 1
                flag_label = cell["flag"] or ("[blank]" if cell["flag_column"] else "[absent]")
                flags[flag_label] += 1
            if count == 0:
                print("no matching cells", file=sys.stderr)
                return 3
            if options.action == "cells":
                staged.seek(0)
                shutil.copyfileobj(staged, sys.stdout)
            elif options.action == "cross":
                columns = ("expo", "station", "parameter", "unit", "family", "state", "flag", "meaning",
                           "count", "first_line", "value_column", "flag_column")
                table = csv.writer(sys.stdout, lineterminator="\n")
                table.writerow(columns)
                for signature, (frequency, witness) in sorted(combinations.items()):
                    table.writerow((*signature, frequency, witness["line"], witness["value_column"], witness["flag_column"]))
            else:
                report = []
                for key, (states, flags) in sorted(groups.items()):
                    entry = dict(zip(("expo", "station", "parameter", "unit", "family"), key))
                    entry["total"] = states.total()
                    for state in ("present", "missing", "legacy_missing", "blank"):
                        entry[state] = states[state]
                    entry["flags"] = dict(sorted(flags.items()))
                    report.append(entry)
                if options.json:
                    source.seek(0)
                    digest = hashlib.file_digest(source.buffer, "sha256").hexdigest()
                    print(json.dumps({"sha256": digest, "legacy_fill": options.legacy_fill,
                                      "cells": count, "groups": report}, indent=2))
                else:
                    table = csv.DictWriter(sys.stdout, report[0].keys(), delimiter="\t", lineterminator="\n")
                    table.writeheader()
                    for entry in report:
                        entry["flags"] = " ".join(f"{f}={n}" for f, n in entry["flags"].items())
                        table.writerow(entry)
    except (OSError, UnicodeError, FormatError) as error:
        print(f"bottle-flags: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
