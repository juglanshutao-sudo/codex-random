#!/usr/bin/env python3
"""Inspect stored NetCDF codes and export reproducible CF decoding decisions."""
import argparse
import csv
import hashlib
import json
import math
import os
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

import numpy as np
from scipy.io import netcdf_file


VERSION = "1.0.0"
STATES = ("valid", "fill", "missing", "nonfinite", "below", "above", "overflow")
DEFAULT_FILL = {"i1": -127, "i2": -32767, "i4": -2147483647,
                "f4": 9.969209968386869e36, "f8": 9.969209968386869e36}
FIELDS = ("sha256", "variable", "index", "coordinates", "stored", "packed",
          "status", "physical", "units", "selection")
ATTRS = ("_FillValue", "missing_value", "valid_range", "valid_min", "valid_max",
         "scale_factor", "add_offset", "_Unsigned", "units", "long_name", "standard_name")


def public(value):
    if isinstance(value, (list, tuple, np.ndarray)):
        return [public(item) for item in value]
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    return value


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


@contextmanager
def open_data(path):
    with path.open("rb") as stream:
        magic = stream.read(4)
    if magic not in (b"CDF\x01", b"CDF\x02"):
        raise ValueError("expected a NetCDF classic or 64-bit-offset file (CDF-1/2)")
    with netcdf_file(path, mmap=True, maskandscale=False) as dataset:
        yield dataset


class Rule:
    """Reasons are mutually exclusive. Stored equality is exact, including NaN fill."""
    def __init__(self, var):
        attrs = var._attributes
        self.dtype = var.data.dtype
        key = f"{self.dtype.kind}{self.dtype.itemsize}"
        if key not in DEFAULT_FILL:
            raise ValueError(f"unsupported numeric storage type {self.dtype}")
        flag = str(public(attrs.get("_Unsigned", "false"))).lower()
        if flag not in ("false", "true") or (flag == "true" and self.dtype.kind != "i"):
            raise ValueError("_Unsigned must be true/false and true requires signed integer storage")
        self.unsigned = flag == "true"
        self.packed_type = np.dtype(self.dtype.str.replace("i", "u")) if self.unsigned else self.dtype
        self.warnings = []

        def numbers(name, count=None):
            values = np.asarray(attrs[name]).reshape(-1)
            if values.dtype.kind not in "iuf" or values.size == 0 or (count and values.size != count):
                raise ValueError(f"{name} needs {count or 'one or more'} numeric value(s)")
            return values

        def codes(name, count=None):
            values = numbers(name, count)
            if self.dtype.kind == "i":
                limits = np.iinfo(self.dtype)
                if any(not math.isfinite(float(v)) or int(v) != v or
                       not limits.min <= int(v) <= limits.max for v in values):
                    raise ValueError(f"{name} cannot be represented in stored {self.dtype}")
            cast = values.astype(self.dtype)
            if not np.array_equal(cast, values, equal_nan=True):
                raise ValueError(f"{name} loses precision in stored {self.dtype}")
            return self.packed(cast).tolist()

        def transform(name, default):
            if name not in attrs:
                return default
            value = float(numbers(name, 1)[0])
            if not math.isfinite(value):
                raise ValueError(f"{name} must be finite")
            return value

        self.scale = transform("scale_factor", 1.)
        self.offset = transform("add_offset", 0.)
        if all(n in attrs for n in ("add_offset", "scale_factor")):
            if np.asarray(attrs["add_offset"]).dtype != np.asarray(attrs["scale_factor"]).dtype:
                self.warnings.append("Scale and offset attribute types differ; decoded in float64.")
        self.fill_source = "explicit" if "_FillValue" in attrs else "default"
        self.fill = (codes("_FillValue", 1)[0] if "_FillValue" in attrs
                     else self.packed(np.array([DEFAULT_FILL[key]], dtype=self.dtype)).item())
        if key == "i1" and "_FillValue" not in attrs:
            self.fill = None
            self.fill_source = "none (byte)"
        self.missing = codes("missing_value") if "missing_value" in attrs else []
        self.lo = self.hi = None
        self.range_source = "explicit"
        if "valid_range" in attrs:
            if "valid_min" in attrs or "valid_max" in attrs:
                raise ValueError("valid_range conflicts with valid_min/valid_max")
            self.lo, self.hi = codes("valid_range", 2)
        elif "valid_min" in attrs or "valid_max" in attrs:
            if "valid_min" in attrs:
                self.lo = codes("valid_min", 1)[0]
            if "valid_max" in attrs:
                self.hi = codes("valid_max", 1)[0]
        else:
            self.range_source = "inferred from fill" if self.fill is not None else "full type"
            if self.fill is not None and math.isfinite(self.fill):
                direction = -1 if self.fill > 0 else 1
                edge = self.fill + direction
                if self.dtype.kind == "f":
                    ftype = self.dtype.type
                    towards = ftype(math.copysign(math.inf, direction))
                    edge = np.nextafter(np.nextafter(ftype(self.fill), towards), towards).item()
                if direction < 0:
                    self.hi = edge
                else:
                    self.lo = edge
        if any(v is not None and not math.isfinite(v) for v in (self.lo, self.hi)):
            raise ValueError("valid bounds must be finite")
        if self.lo is not None and self.hi is not None and self.lo > self.hi:
            raise ValueError("valid bounds are reversed")

    def packed(self, raw):
        return raw.view(self.packed_type) if self.unsigned else raw

    def apply(self, raw):
        packed = self.packed(raw)
        state = np.zeros(packed.shape, dtype=np.uint8)

        def mark(condition, code):
            state[(state == 0) & condition] = code

        def equal(value):
            return np.isnan(packed) if isinstance(value, float) and math.isnan(value) else packed == value

        if self.fill is not None:
            mark(equal(self.fill), 1)
        for value in self.missing:
            mark(equal(value), 2)
        mark(~np.isfinite(packed), 3)
        if self.lo is not None:
            mark(packed < self.lo, 4)
        if self.hi is not None:
            mark(packed > self.hi, 5)
        keep = state == 0
        result = np.full(packed.shape, np.nan)
        with np.errstate(over="ignore", invalid="ignore"):
            result[keep] = packed[keep].astype("f8") * self.scale + self.offset
        mark(~np.isfinite(result), 6)
        return packed, state, result

    def description(self):
        return {"fill": public(self.fill), "fill_source": self.fill_source,
                "missing": public(self.missing), "effective_min": self.lo,
                "effective_max": self.hi, "range_source": self.range_source,
                "unsigned": self.unsigned, "scale": self.scale, "offset": self.offset,
                "warnings": self.warnings}


def describe(var):
    return {"dimensions": list(var.dimensions), "shape": list(var.shape),
            "dtype": str(var.data.dtype),
            "attributes": {n: public(v) for n, v in var._attributes.items() if n in ATTRS}}


def point_index(text, shape):
    try:
        coords = tuple(int(x) for x in text.split(",")) if text != "scalar" else ()
        if len(coords) != len(shape) or any(x < 0 or x >= n for x, n in zip(coords, shape)):
            raise ValueError
    except ValueError:
        raise ValueError(f"point {text!r} is outside zero-based shape {shape}") from None
    return int(np.ravel_multi_index(coords, shape)) if shape else 0


def scan(dataset, name, points, per_status, chunk_size, sha):
    if name not in dataset.variables:
        raise ValueError(f"unknown variable {name!r}; run list for names")
    var = dataset.variables[name]
    rule = Rule(var)
    shape = var.shape
    total = math.prod(shape)
    requested = {point_index(p, shape) for p in points}
    counts = np.zeros(len(STATES), dtype=np.int64)
    taken = [0] * len(STATES)
    samples = {}
    extrema = None
    coordinate_vars = {}
    for dim in var.dimensions:
        axis = dataset.variables.get(dim)
        if axis is not None and axis.dimensions == (dim,) and axis.data.dtype.kind in "iuf":
            coordinate_vars[dim] = (axis, Rule(axis))

    for start in range(0, total, chunk_size):
        stop = min(start + chunk_size, total)
        raw = var.data.flat[start:stop]
        packed, states, physical = rule.apply(raw)
        counts += np.bincount(states, minlength=len(STATES))
        valid = physical[states == 0]
        if valid.size:
            edges = (float(valid.min()), float(valid.max()))
            extrema = edges if extrema is None else (min(extrema[0], edges[0]), max(extrema[1], edges[1]))
        chosen = {i - start for i in requested if start <= i < stop}
        for code in range(len(STATES)):
            need = per_status - taken[code]
            if need:
                found = np.flatnonzero(states == code)[:need]
                chosen.update(map(int, found))
                taken[code] += len(found)
        for local in sorted(chosen):
            position = start + local
            ids = [int(i) for i in np.unravel_index(position, shape)] if shape else []
            coordinates = {}
            for dim, i in zip(var.dimensions, ids):
                if dim in coordinate_vars:
                    axis, axis_rule = coordinate_vars[dim]
                    _, flag, value = axis_rule.apply(axis.data[i:i+1])
                    coordinates[dim] = {"value": public(value[0]) if flag[0] == 0 else None,
                                        "units": public(axis._attributes.get("units", ""))}
            samples[position] = dict(zip(FIELDS, (
                sha, name, compact(ids), compact(coordinates), public(raw[local]), public(packed[local]),
                STATES[states[local]], float(physical[local]) if states[local] == 0 else "",
                public(var._attributes.get("units", "")), "requested" if position in requested else "example")))
    summary = {"schema_version": 1, "tool_version": VERSION, "sha256": sha,
               "variable": name, **describe(var), "rule": rule.description(),
               "total": total, "counts": dict(zip(STATES, map(int, counts))),
               "physical_range": extrema, "sample_rows": len(samples)}
    return summary, [samples[i] for i in sorted(samples)]


def file_state(path):
    stat = path.stat()
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns


def run(args):
    path = Path(args.file)
    if args.command == "list":
        with open_data(path) as dataset:
            info = {k: describe(v) for k, v in dataset.variables.items()}
        print(json.dumps(info, ensure_ascii=False, indent=2))
        return
    if args.chunk_size < 1 or not 0 <= args.per_status <= 10000:
        raise ValueError("chunk-size must be positive and per-status must be 0..10000")
    output = Path(args.out)
    if output.exists():
        raise ValueError(f"destination exists: {output}")
    before = file_state(path)
    sha = digest(path)
    with open_data(path) as dataset:
        summary, rows = scan(dataset, args.variable, args.point, args.per_status, args.chunk_size, sha)
    if file_state(path) != before:
        raise ValueError("source file changed during scan")
    summary.update(source_name=path.name, size_bytes=before[2])
    with tempfile.TemporaryDirectory(prefix=".cf-lens-", dir=output.parent) as tmp:
        staging = Path(tmp) / "report"
        staging.mkdir()
        (staging / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf-8")
        with (staging / "samples.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        os.rename(staging, output)
    print(f"{summary['total']} values; {summary['counts']['valid']} valid; {len(rows)} sample rows → {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    ls = subs.add_parser("list", help="list variables, shapes, units and packing attributes as JSON")
    ls.add_argument("file")
    audit = subs.add_parser("audit", help="scan a variable and write summary.json and samples.csv")
    audit.add_argument("file")
    audit.add_argument("variable")
    audit.add_argument("--out", required=True, help="new report directory in an existing parent directory")
    audit.add_argument("--point", action="append", default=[], help="zero-based indices in native dimension order, e.g. 0,1; 'scalar' for 0-D")
    audit.add_argument("--per-status", type=int, default=1, help="first N examples of each status in native order (default 1)")
    audit.add_argument("--chunk-size", type=int, default=65536, help="maximum values per decoding block")
    try:
        run(parser.parse_args())
    except (ValueError, OSError, TypeError, IndexError, EOFError, OverflowError) as exc:
        parser.exit(2, f"cf-lens: {exc}\n")


if __name__ == "__main__":
    main()
