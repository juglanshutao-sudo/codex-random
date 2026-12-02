"""Audit and reversibly repack CF timeSeries ragged arrays in classic NetCDF files."""
import argparse
import base64
from dataclasses import dataclass, replace
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

import numpy as np
from scipy.io import netcdf_file


class Problem(ValueError):
    """An input, transformation or verification problem understandable to an operator."""


@dataclass
class Variable:
    kind: str
    dims: tuple
    attrs: dict
    data: np.ndarray


@dataclass
class Dataset:
    version: int
    dims: dict
    attrs: dict
    variables: dict

    def size(self, dim):
        n = self.dims[dim]
        if n is None:
            sizes = {v.data.shape[v.dims.index(dim)] for v in self.variables.values() if dim in v.dims}
            if len(sizes) != 1:
                raise Problem(f"inconsistent or unused record dimension {dim}")
            return sizes.pop()
        return n


@dataclass
class Layout:
    kind: str
    marker: str
    station: str
    sample: str
    owners: np.ndarray
    counts: np.ndarray
    warnings: list


META = "cf_repack_provenance"
ORDER = "cf_repack_source_row"


def read(path):
    with open(path, "rb") as stream:
        magic = stream.read(4)
    if magic not in {b"CDF\x01", b"CDF\x02"}:
        raise Problem("expected a NetCDF-3 CDF-1 or CDF-2 file")
    with netcdf_file(path, "r", mmap=False, maskandscale=False) as f:
        variables = {n: Variable(v.typecode(), v.dimensions, dict(v._attributes), v.data)
                     for n, v in f.variables.items()}
        return Dataset(magic[3], dict(f.dimensions), dict(f._attributes), variables)


class ClassicWriter(netcdf_file):
    """Ensure scalar fixed variables precede the interleaved record section.

    SciPy sorts fixed variables by shape and record variables as (-1,).
    A scalar's empty shape sorts last, putting it inside the record section.
    All serialization except the ordering of variables stays in SciPy.
    """
    def _write_var_array(self):
        from scipy.io._netcdf import NC_VARIABLE

        if not self.variables:
            return super()._write_var_array()
        names = sorted(self.variables, key=lambda name: self.variables[name].isrec)
        self.fp.write(NC_VARIABLE)
        self._pack_int(len(names))
        for name in names:
            self._write_var_metadata(name)
        self.__dict__["_recsize"] = sum(v._vsize for v in self.variables.values() if v.isrec)
        for name in names:
            self._write_var_data(name)


def write(path, model):
    with ClassicWriter(path, "w", version=model.version, maskandscale=False) as f:
        for n, v in model.dims.items():
            f.createDimension(n, v)
        for n, v in model.attrs.items():
            setattr(f, n, v)
        for n, v in model.variables.items():
            out = f.createVariable(n, v.kind, v.dims)
            for key, attr in v.attrs.items():
                setattr(out, key, attr)
            if v.dims:
                out[:] = v.data
            else:
                out.data[...] = v.data


def label(value):
    return value.decode("utf-8") if isinstance(value, bytes) else str(value)


def check_references(ds):
    for name, var in ds.variables.items():
        for key in ("coordinates", "ancillary_variables", "bounds"):
            if key not in var.attrs:
                continue
            for target in label(var.attrs[key]).split():
                if target not in ds.variables:
                    raise Problem(f"{name}.{key} references absent variable {target}")


def check_measurements(ds, station, sample, owners):
    times = []
    for name, v in ds.variables.items():
        for ref in label(v.attrs.get("coordinates", b"")).split():
            coord = ds.variables[ref]
            if sample in v.dims:
                allowed = set(v.dims) | {station}
                spatial = coord.data.dtype.kind == "S" and len(coord.dims) > 1
                axes = coord.dims[:-1] if spatial else coord.dims
                if not set(axes).issubset(allowed):
                    raise Problem(f"{name}.coordinates: {ref} has incompatible dimensions")
        if "bounds" in v.attrs:
            bound = ds.variables[label(v.attrs["bounds"])]
            if bound.dims[:-1] != v.dims or len(bound.dims) != len(v.dims) + 1:
                raise Problem(f"{name}.bounds must have coordinate dimensions followed by a vertex dimension")
        if v.dims == (sample,) and (label(v.attrs.get("standard_name", "")) == "time"
                                    or label(v.attrs.get("axis", "")).upper() == "T"):
            times.append((name, v))
    if not times:
        return ["no time coordinate marked standard_name=time or axis=T along the sample dimension"]
    grouped = np.argsort(owners, kind="stable")
    same_station = owners[grouped][1:] == owners[grouped][:-1]
    for name, v in times:
        if v.data.dtype.kind not in "ifu":
            raise Problem(f"{name}: expected numeric time coordinate")
        ticks = v.data[grouped]
        fills = [*np.atleast_1d(v.attrs.get("missing_value", [])), *np.atleast_1d(v.attrs.get("_FillValue", []))]
        if not np.isfinite(ticks).all() or any(np.any(ticks == fill) for fill in fills):
            raise Problem(f"{name}: assigned observations have missing times")
        scale = v.attrs.get("scale_factor", 1)
        increasing = ticks[1:] > ticks[:-1] if scale > 0 else ticks[1:] < ticks[:-1]
        if scale == 0 or np.any(same_station & ~increasing):
            raise Problem(f"{name}: times must strictly increase within each station")
    return []


def inspect(ds):
    if label(ds.attrs.get("featureType", "")).lower() != "timeseries":
        raise Problem("featureType must be timeSeries")
    check_references(ds)
    markers = [(n, attr) for n, v in ds.variables.items() for attr in
               ("sample_dimension", "instance_dimension") if attr in v.attrs]
    if len(markers) != 1:
        raise Problem(f"expected one count or index marker, found {len(markers)}")
    name, attr = markers[0]
    var = ds.variables[name]
    if len(var.dims) != 1 or var.data.dtype.kind not in "iu":
        raise Problem(f"{name} must be a one-dimensional integer marker")
    if any(key in var.attrs for key in ("scale_factor", "add_offset", "_Unsigned")):
        raise Problem(f"encoded layout marker {name} is unsupported")
    referenced = label(var.attrs[attr])
    if referenced not in ds.dims or referenced == var.dims[0]:
        raise Problem(f"{name}.{attr} must name a distinct existing dimension")
    indexed = attr == "instance_dimension"
    station, sample = (referenced, var.dims[0]) if indexed else (var.dims[0], referenced)
    stations, samples = ds.size(station), ds.size(sample)
    for n, v in ds.variables.items():
        if v.dims.count(sample) > 1:
            raise Problem(f"{n} repeats the sample dimension")
    raw = var.data.astype("i8")
    missing = np.zeros(raw.shape, dtype=bool)
    default_fill = {1: -127, 2: -32767, 4: -2147483647}[var.data.dtype.itemsize]
    for fill in [var.attrs.get("_FillValue", default_fill), *np.atleast_1d(var.attrs.get("missing_value", []))]:
        missing |= raw == fill

    if indexed:
        if missing.any():
            raise Problem(f"{name} has reserved unassigned samples; complete the stream before repacking")
        if np.any((raw < 0) | (raw >= stations)):
            raise Problem(f"{name} contains a station index outside [0, {stations})")
        owners = raw
        counts = np.bincount(owners, minlength=stations)
    else:
        counts = np.where(missing, 0, raw)
        if np.any(counts < 0) or int(counts.sum()) != samples:
            raise Problem(f"{name} must contain nonnegative counts covering exactly {samples} samples")
        owners = np.repeat(np.arange(stations), counts)

    warnings = check_measurements(ds, station, sample, owners)
    ids = [n for n, v in ds.variables.items() if label(v.attrs.get("cf_role", "")) == "timeseries_id"]
    if not ids:
        warnings.append("no timeseries_id station identifier")
    elif len(ids) != 1:
        raise Problem("multiple timeseries_id variables")
    else:
        idv = ds.variables[ids[0]]
        char = idv.data.dtype.kind == "S"
        if not idv.dims or idv.dims[0] != station or len(idv.dims) not in ((1, 2) if char else (1,)):
            raise Problem(f"{ids[0]} must contain one identifier per {station}")
        identifiers = [i.tobytes().rstrip(b"\0 ") if char else i.item() for i in idv.data]
        if len(set(identifiers)) != stations:
            raise Problem(f"{ids[0]} contains duplicate station identifiers")
    return Layout("indexed" if indexed else "contiguous", name, station, sample, owners, counts, warnings)


def pack_attr(value):
    if isinstance(value, bytes):
        return {"text": base64.b64encode(value).decode()}
    a = np.asarray(value)
    return {"dtype": a.dtype.str, "shape": list(a.shape), "bytes": base64.b64encode(a.tobytes()).decode()}


def unpack_attr(item):
    if "text" in item:
        return base64.b64decode(item["text"], validate=True)
    dtype = np.dtype(item["dtype"])
    if dtype.kind not in "if" or dtype.itemsize not in {1, 2, 4, 8}:
        raise Problem("unsupported provenance attribute type")
    arr = np.frombuffer(base64.b64decode(item["bytes"], validate=True), dtype=dtype).reshape(item["shape"])
    return arr if arr.ndim else arr[()]


def metadata_hash(doc, order, owners):
    h = hashlib.sha256(json.dumps(doc, sort_keys=True, separators=(",", ":")).encode())
    for a in (order, owners):
        h.update(np.asarray(a, dtype=">i8").tobytes())
    return h.hexdigest()


def checked_record(ds, lay):
    if META not in ds.attrs:
        return None
    try:
        doc = json.loads(label(ds.attrs[META]))
        order_var = ds.variables[ORDER]
        if order_var.dims != (lay.sample,) or order_var.data.dtype.kind != "i":
            raise Problem("invalid record-order variable")
        order = order_var.data.astype("i8")
        if not np.array_equal(np.sort(order), np.arange(len(order))):
            raise Problem("source rows do not form a permutation")
        signature = doc.pop("digest")
        opposite = "contiguous" if lay.kind == "indexed" else "indexed"
        if (doc["version"] != 1 or doc["kind"] != opposite or doc["sample"] != lay.sample
                or doc["station"] != lay.station or doc["current_marker"] != lay.marker
                or signature != metadata_hash(doc, order, lay.owners)):
            raise Problem("provenance does not match the station layout or source rows")
        return doc, order
    except (KeyError, TypeError, IndexError, json.JSONDecodeError) as error:
        raise Problem("incomplete repack provenance") from error


def unique_name(base, ds):
    n = base
    i = 1
    while n in ds.variables or n in ds.dims:
        n = f"{base}_{i}"
        i += 1
    return n


def repack(ds, target):
    lay = inspect(ds)
    record = checked_record(ds, lay)
    if lay.kind == target:
        raise Problem(f"dataset already has {target} layout")
    old = ds.variables[lay.marker]
    attrs = dict(ds.attrs)
    if record:
        doc, original_rows = record
        order = np.argsort(original_rows)
        name = doc["name"]
        if name in ds.variables or name in (META, ORDER):
            raise Problem("restored marker name collides with an existing variable")
        kind = doc["type"]
        marker_attrs = {key: unpack_attr(v) for key, v in doc["attrs"].items()}
        attrs.pop(META)
    else:
        if ORDER in ds.variables or ORDER in ds.dims:
            raise Problem(f"reserved name {ORDER} is already in use")
        order = np.argsort(lay.owners, kind="stable") if target == "contiguous" else np.arange(len(lay.owners))
        name = unique_name("station_index" if target == "indexed" else "row_size", ds)
        kind = "i"
        marker_attrs = ({"instance_dimension": lay.station.encode()} if target == "indexed"
                        else {"sample_dimension": lay.sample.encode()})

    if target == "indexed":
        values = lay.owners[order]
        marker_dim = lay.sample
    else:
        values = lay.counts.copy()
        marker_dim = lay.station
        if record:
            for pos, value in doc["empty_encodings"]:
                values[pos] = value
    if values.size and (values.max() > np.iinfo(kind).max or values.min() < np.iinfo(kind).min):
        raise Problem("layout marker exceeds integer storage range")
    if len(order) > 2**31 - 1:
        raise Problem("source row exceeds classic int32 storage range")

    variables = {}
    for key, v in ds.variables.items():
        if key == lay.marker or (record and key == ORDER):
            continue
        if lay.sample in v.dims:
            v = replace(v, data=np.take(v.data, order, axis=v.dims.index(lay.sample)))
        variables[key] = v
    variables[name] = Variable(kind, (marker_dim,), marker_attrs, values.astype(kind))
    if not record:
        offsets = []
        if lay.kind == "contiguous":
            offsets = [[int(j), int(old.data[j])] for j in np.flatnonzero(old.data != lay.counts)]
        doc = {"version": 1, "kind": lay.kind, "sample": lay.sample, "station": lay.station,
               "name": lay.marker, "type": old.kind, "attrs": {k: pack_attr(v) for k, v in old.attrs.items()},
               "current_marker": name, "empty_encodings": offsets}
        doc["digest"] = metadata_hash(doc, order, lay.owners[order])
        attrs[META] = json.dumps(doc, sort_keys=True).encode()
        variables[ORDER] = Variable("i", (lay.sample,), {"long_name": b"record number in source file"},
                                    order.astype("i"))
    return Dataset(ds.version, ds.dims, attrs, variables)


def compare(a, b):
    def equal_attrs(x, y):
        return x.keys() == y.keys() and all(pack_attr(x[k]) == pack_attr(y[k]) for k in x)
    if a.version != b.version or a.dims != b.dims or not equal_attrs(a.attrs, b.attrs):
        raise Problem("global attributes, dimensions or file format differ")
    if a.variables.keys() != b.variables.keys():
        raise Problem("variable names differ")
    for key, x in a.variables.items():
        y = b.variables[key]
        if x.dims != y.dims or x.kind != y.kind or not equal_attrs(x.attrs, y.attrs):
            raise Problem(f"{key}: schema or attributes differ")
        if x.data.shape != y.data.shape or x.data.tobytes() != y.data.astype(x.data.dtype, copy=False).tobytes():
            raise Problem(f"{key}: encoded data differ")


def publish(model, path):
    """Read back and verify the entire output before a no-replace atomic link."""
    path = Path(path)
    if path.exists():
        raise Problem(f"output already exists: {path}")
    fd, staged = tempfile.mkstemp(dir=path.parent, prefix=".cf-repack-", suffix=".nc")
    os.close(fd)
    try:
        write(staged, model)
        reopened = read(staged)
        compare(model, reopened)
        layout = inspect(reopened)
        checked_record(reopened, layout)
        os.link(staged, path)
    finally:
        os.unlink(staged)


def summary(ds):
    lay = inspect(ds)
    return {"layout": lay.kind, "marker": lay.marker, "instance_dimension": lay.station,
            "sample_dimension": lay.sample, "stations": len(lay.counts), "samples": len(lay.owners),
            "counts": lay.counts.tolist(), "sample_variables": sorted(n for n, v in ds.variables.items()
                if lay.sample in v.dims and n != lay.marker and n != ORDER),
            "has_inverse": checked_record(ds, lay) is not None, "warnings": lay.warnings}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("audit", help="inspect CF station/sample ownership and references").add_argument("input")
    transform = commands.add_parser("repack", help="convert layout, or restore an earlier conversion")
    transform.add_argument("input")
    transform.add_argument("output")
    transform.add_argument("--to", required=True, choices=["indexed", "contiguous"])
    verify = commands.add_parser("verify", help="compare raw variable values, dimensions, types and attributes")
    verify.add_argument("input")
    verify.add_argument("other")
    args = parser.parse_args(argv)
    try:
        ds = read(args.input)
        if args.action == "audit":
            out = summary(ds)
        elif args.action == "verify":
            compare(ds, read(args.other))
            out = {"equivalent": True, "variables": len(ds.variables)}
        else:
            result = repack(ds, args.to)
            publish(result, args.output)
            out = summary(result)
        print(json.dumps(out, ensure_ascii=False))
        return 0
    except (ValueError, TypeError, KeyError, IndexError, OverflowError, OSError) as error:
        print(f"cf-ragged-repack: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
