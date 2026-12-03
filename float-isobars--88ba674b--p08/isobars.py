"""Compare adjacent Core Argo cycles on pressure surfaces with source witnesses."""
import argparse
import csv
import hashlib
import json
import math
import sys
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.io import netcdf_file


def chars(value):
    return np.asarray(value).tobytes().decode("ascii").strip(" \x00")


def number(var, value):
    value = float(value)
    if not math.isfinite(value):
        return None
    for attr in ("_FillValue", "missing_value"):
        if value in np.atleast_1d(getattr(var, attr, ())):
            return None
    return value


def column(ds, name, dims=None):
    if name not in ds.variables:
        raise ValueError(f"missing variable {name}")
    var = ds.variables[name]
    if dims and var.dimensions != dims:
        raise ValueError(f"{name} must have dimensions {dims}")
    if hasattr(var, "scale_factor") or hasattr(var, "add_offset"):
        raise ValueError(f"packed variable unsupported: {name}")
    return var


class Series:
    def __init__(self, samples, qc, dtype):
        self.groups = defaultdict(list)
        self.missing = []
        self.counts = Counter()
        self.dtype = np.dtype(dtype)
        for level, (p, value, p_flag, v_flag) in enumerate(samples):
            status = "ok"
            if p is None:
                self.missing.append(level)
                status = "missing_pressure"
            elif value is None:
                status = "missing_parameter"
            elif p_flag not in qc or v_flag not in qc:
                status = "qc_rejected"
            self.counts[status] += 1
            if p is not None:
                self.groups[p].append(dict(level=level, p=p, v=value, pq=p_flag, vq=v_flag,
                                           status=status))
        self.pressures = sorted(self.groups)

    def sample(self, target, max_gap):
        # Compare exact hits at the pressure column's native floating precision.
        native = (float(self.dtype.type(target)) if abs(target) <= np.finfo(self.dtype).max
                  else target)
        index = bisect_left(self.pressures, native)
        if native in self.groups:
            bracket = [native]
        elif not self.pressures:
            return dict(status="no_pressure", value=None, nodes=[])
        elif index == 0 or index == len(self.pressures):
            return dict(status="outside_range", value=None, nodes=[])
        else:
            bracket = self.pressures[index - 1:index + 1]

        nodes = [self.groups[p] for p in bracket]
        result = dict(status="exact", value=None, nodes=nodes)
        support = []
        for group in nodes:
            accepted = [row for row in group if row["status"] == "ok"]
            if not accepted:
                result["status"] = group[0]["status"]
                return result
            if len({row["v"] for row in accepted}) > 1:
                result["status"] = "pressure_conflict"
                return result
            support.append(accepted)
        if len(support) == 1:
            row = support[0][0]
            result.update(value=row["v"], selected_levels=[row["level"]])
            return result
        gap = bracket[1] - bracket[0]
        if gap > max_gap:
            result["status"] = "gap_too_wide"
            return result

        # Any valid pair must be within a contiguous pressure segment. Among equally
        # valued duplicates choose the nearest pair in file order, with stable ties.
        stream = sorted((row["level"], side, row) for side, group in enumerate(support) for row in group)
        best = None
        nearest_blocked = None
        for (i, side, first_row), (j, other, second_row) in zip(stream, stream[1:]):
            if side == other:
                continue
            blocked = self.missing[bisect_right(self.missing, i):bisect_left(self.missing, j)]
            distance_key = (j - i, i)
            if blocked:
                if nearest_blocked is None or distance_key < nearest_blocked[0]:
                    nearest_blocked = (distance_key, blocked)
            elif best is None or distance_key < best[0]:
                lower, upper = (first_row, second_row) if side == 0 else (second_row, first_row)
                best = (distance_key, lower, upper)
        if best is None:
            result.update(status="missing_pressure_between", blocked_levels=nearest_blocked[1])
            return result
        _, lower, upper = best
        result["selected_levels"] = [lower["level"], upper["level"]]
        weight = (target - lower["p"]) / gap
        result.update(status="linear", upper_weight=weight,
                      value=lower["v"] + weight * (upper["v"] - lower["v"]))
        return result


def read_profile(ds, index, params, qc):
    def text_at(key):
        var = column(ds, key)
        if var.dimensions[0] != "N_PROF":
            raise ValueError(f"{key} must start with N_PROF")
        return chars(var[index])
    mode = text_at("DATA_MODE")
    direction = text_at("DIRECTION")
    platform = text_at("PLATFORM_NUMBER")
    cycle_var = column(ds, "CYCLE_NUMBER", ("N_PROF",))
    cycle = number(cycle_var, cycle_var[index])
    if mode not in ("R", "A", "D") or direction not in ("A", "D"):
        raise ValueError(f"profile {index}: invalid DATA_MODE or DIRECTION")
    if not platform.isdigit() or cycle is None or cycle < 0 or not cycle.is_integer():
        raise ValueError(f"profile {index}: invalid float/cycle identity")
    scheme = text_at("VERTICAL_SAMPLING_SCHEME") if "VERTICAL_SAMPLING_SCHEME" in ds.variables else ""
    suffix = "" if mode == "R" else "_ADJUSTED"
    info = dict(index=index, platform=platform, cycle=int(cycle), direction=direction,
                scheme=scheme, mode=mode, columns={}, counts={})
    series = {}
    for param in params:
        p_col, v_col = "PRES" + suffix, param + suffix
        names = [p_col, v_col, p_col + "_QC", v_col + "_QC"]
        p, v, pq, vq = [column(ds, name, ("N_PROF", "N_LEVELS")) for name in names]
        if p.data.dtype.kind != "f" or v.data.dtype.kind != "f":
            raise ValueError("pressure and parameter must use unpacked floating point columns")
        p_units, v_units = chars(p.units), chars(v.units)
        allowed = {"TEMP": {"degree_celsius", "degrees_celsius"}, "PSAL": {"psu", "1", "1e-3"}}
        if p_units.lower() not in {"dbar", "decibar", "decibars"} or v_units.lower() not in allowed[param]:
            raise ValueError(f"unsupported units: {p_col}={p_units}, {v_col}={v_units}")
        values = ((number(p, pressure), number(v, value), chars(p_flag), chars(v_flag))
                  for pressure, value, p_flag, v_flag in zip(p[index], v[index], pq[index], vq[index]))
        series[param] = Series(values, qc, p.data.dtype)
        info["columns"][param] = dict(pressure=p_col, parameter=v_col, pressure_qc=names[2],
                                       parameter_qc=names[3], pressure_unit=p_units, unit=v_units)
        info["counts"][param] = dict(series[param].counts)
    return info, series


def read_file(path, params, qc):
    with path.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
        source.seek(0)
        with netcdf_file(source, mmap=False) as ds:
            if chars(column(ds, "DATA_TYPE")[:]).lower() != "argo profile" or "PARAMETER_DATA_MODE" in ds.variables:
                raise ValueError(f"{path.name}: expected a Core Argo profile file")
            profiles = [read_profile(ds, i, params, qc) for i in range(ds.dimensions["N_PROF"])]
    return dict(name=path.name, sha256=digest), profiles


def group_key(profile):
    # The bracketed comment may report a different sampling range each cycle.
    kind = " ".join(profile["scheme"].split("[", 1)[0].casefold().split())
    return profile["platform"], profile["direction"], kind


def compare(before, after, levels, params, qc, max_gap, indices=None):
    if not levels or any(not math.isfinite(x) for x in levels):
        raise ValueError("pressure levels must be finite")
    if not math.isfinite(max_gap) or max_gap <= 0:
        raise ValueError("max-gap must be positive and finite")
    if not qc or set(qc) - set("0123458"):
        raise ValueError("choose Argo QC flags from 0,1,2,3,4,5,8")
    if not params or set(params) - {"TEMP", "PSAL"}:
        raise ValueError("choose TEMP or PSAL")
    if len(set(params)) != len(params) or len(set(levels)) != len(levels):
        raise ValueError("repeated parameter or pressure level")
    sources, profiles = zip(*(read_file(path, params, qc) for path in (before, after)))
    same = sources[0]["sha256"] == sources[1]["sha256"]
    candidates = []
    if indices is not None:
        for index, items in zip(indices, profiles):
            if index < 0 or index >= len(items):
                raise ValueError("profile index out of range (zero based)")
        candidates.append(tuple(indices))
    else:
        for i, (left, _) in enumerate(profiles[0]):
            matches = [j for j, (right, _) in enumerate(profiles[1])
                       if group_key(left) == group_key(right)
                       and right["cycle"] == left["cycle"] + (0 if same else 1)]
            if same:
                matches = [j for j in matches if i == j]
            if len(matches) > 1:
                raise ValueError("ambiguous sampling scheme; select a pair with --profiles")
            candidates.extend((i, j) for j in matches)
        if len({j for _, j in candidates}) != len(candidates):
            raise ValueError("ambiguous sampling scheme; select a pair with --profiles")
    if not candidates:
        raise ValueError("no matching consecutive cycles, direction and sampling scheme; check input order")
    pairs = []
    for i, j in candidates:
        (left, xs), (right, ys) = profiles[0][i], profiles[1][j]
        if (group_key(left)[:2] != group_key(right)[:2]
                or right["cycle"] != left["cycle"] + (0 if same else 1)
                or (same and i != j)):
            raise ValueError("pair requires same float/direction and next cycle, or identical profile for control")
        rows = []
        for param in params:
            for level in levels:
                a = xs[param].sample(level, max_gap)
                b = ys[param].sample(level, max_gap)
                delta = None if a["value"] is None or b["value"] is None else b["value"] - a["value"]
                rows.append(dict(parameter=param, pressure=level, before=a, after=b, delta=delta))
        pairs.append(dict(before=i, after=j, rows=rows))
    return dict(version=1, sources=sources, self_control=same,
                policy=dict(qc=qc, max_gap_dbar=max_gap, parameters=params, levels_dbar=levels),
                profiles=[[p for p, _ in items] for items in profiles], pairs=pairs,
                unpaired=[[i for i in range(len(items)) if not any(c[side] == i for c in candidates)]
                          for side, items in enumerate(profiles)])


def table(report):
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(["first_profile", "next_profile", "param", "dbar", "first", "next",
                     "next_minus_first", "first_status", "next_status"])
    for pair in report["pairs"]:
        for row in pair["rows"]:
            a, b = row["before"], row["after"]
            writer.writerow([pair["before"], pair["after"], row["parameter"], row["pressure"],
                             a["value"], b["value"], row["delta"], a["status"], b["status"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="action", required=True)
    run = cmds.add_parser("compare", help="print a JSON report with source brackets")
    run.add_argument("before", type=Path)
    run.add_argument("after", type=Path)
    run.add_argument("--levels", nargs="+", type=float, required=True, metavar="DBAR")
    run.add_argument("--params", nargs="+", choices=["TEMP", "PSAL"], default=["TEMP", "PSAL"])
    run.add_argument("--qc", default="1", help="concatenated allowed QC digits, e.g. 12")
    run.add_argument("--max-gap", type=float, default=20, help="maximum bracket span in dbar")
    run.add_argument("--profiles", type=int, nargs=2, metavar=("FIRST", "NEXT"),
                     help="explicit zero-based profile pair")
    view = cmds.add_parser("table", help="render a saved JSON report as TSV")
    view.add_argument("report", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "table":
            table(json.loads(args.report.read_text(encoding="utf-8")))
        else:
            report = compare(args.before, args.after, args.levels, args.params, args.qc,
                             args.max_gap, args.profiles)
            print(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False))
    except (ValueError, TypeError, OSError, KeyError, IndexError, AttributeError) as exc:
        parser.exit(2, f"isobars: {exc}\n")


if __name__ == "__main__":
    main()
