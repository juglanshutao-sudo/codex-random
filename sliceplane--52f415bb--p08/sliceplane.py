"""Audit the geometry of classic single-frame DICOM image series."""
import argparse
from collections import Counter, defaultdict
from itertools import pairwise, product
import json
import math
import os
from pathlib import Path
from statistics import median
import sys
from struct import error as StructError
import tempfile
import warnings

import pydicom
from pydicom.errors import InvalidDicomError
from pydicom.filereader import read_file_meta_info
from pydicom.uid import CTImageStorage, MRImageStorage

FORMAT = "sliceplane.geometry.v1"
TAGS = ("SOPClassUID", "SOPInstanceUID", "StudyInstanceUID", "SeriesInstanceUID",
        "FrameOfReferenceUID", "NumberOfFrames", "InstanceNumber", "ImagePositionPatient",
        "ImageOrientationPatient", "Rows", "Columns", "PixelSpacing", "SliceThickness")
PAIR_BUDGET = 10000


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0]]


def unit(vector):
    length = math.hypot(*vector)
    return [v / length for v in vector]


def angle(a, b):
    return math.degrees(math.atan2(math.hypot(*cross(a, b)), dot(a, b)))


def field(ds, key):
    value = getattr(ds, key, None)
    if value is None or value == "":
        raise ValueError(f"missing {key}")
    return value


def vector(ds, key, size):
    values = field(ds, key)
    if isinstance(values, (str, bytes)) or not hasattr(values, "__len__") or len(values) != size:
        raise ValueError(f"{key} requires {size} values")
    data = [float(x) for x in values]
    if any(not math.isfinite(x) or abs(x) > 1e12 for x in data):
        raise ValueError(f"{key} outside supported finite range (absolute limit 1e12)")
    return data


def read_geometry(path, label):
    with warnings.catch_warnings(record=True) as notices:
        warnings.simplefilter("always")
        syntax = str(field(read_file_meta_info(path), "TransferSyntaxUID"))
        if syntax not in ("1.2.840.10008.1.2", "1.2.840.10008.1.2.1"):
            raise ValueError(f"unsupported transfer syntax {syntax}")
        ds = pydicom.dcmread(path, specific_tags=TAGS, stop_before_pixels=True)
        if int(getattr(ds, "NumberOfFrames", 1)) != 1:
            raise ValueError("multiframe object; per-frame geometry is outside scope")
        if str(field(ds, "SOPClassUID")) not in (str(CTImageStorage), str(MRImageStorage)):
            raise ValueError("unsupported SOP class (only classic CT/MR)")
        uid = str(field(ds, "SOPInstanceUID"))
        if str(field(ds.file_meta, "MediaStorageSOPClassUID")) != str(ds.SOPClassUID) or str(
                field(ds.file_meta, "MediaStorageSOPInstanceUID")) != uid:
            raise ValueError("file meta SOP identity disagrees with dataset")
        position = vector(ds, "ImagePositionPatient", 3)
        axes = vector(ds, "ImageOrientationPatient", 6)
        row, col = axes[:3], axes[3:]
        if (abs(math.hypot(*row) - 1) > 0.001 or abs(math.hypot(*col) - 1) > 0.001
                or abs(dot(row, col)) > 0.001):
            raise ValueError("invalid ImageOrientationPatient; axes must be orthonormal")
        spacing = vector(ds, "PixelSpacing", 2)
        shape = [int(field(ds, "Rows")), int(field(ds, "Columns"))]
        if min(shape) < 1 or any(step < 0 or (step == 0 and count != 1)
                                 for step, count in zip(spacing, shape)):
            raise ValueError("invalid pixel spacing; zero is permitted only for a singleton dimension")
        group = tuple(str(field(ds, k)) for k in ("StudyInstanceUID", "SeriesInstanceUID", "FrameOfReferenceUID"))
        record = {"file": label, "sop_uid": uid, "patient_position_mm": position,
                  "row_axis": row, "column_axis": col, "shape": shape,
                  "pixel_spacing_mm": spacing, "transfer_syntax": syntax,
                  "instance_number": str(getattr(ds, "InstanceNumber", "")),
                  "nominal_thickness_mm": str(getattr(ds, "SliceThickness", ""))}
        if notices:
            record["reader_warnings"] = [str(n.message) for n in notices]
        return group, record


def plane_groups(records, normal, tolerance):
    for rec in records:
        rec["coordinate_mm"] = dot(rec["patient_position_mm"], normal)
    ordered = sorted(records, key=lambda r: (r["coordinate_mm"], r["sop_uid"], r["file"]))
    groups = []
    for rec in ordered:
        if not groups or rec["coordinate_mm"] - groups[-1][-1]["coordinate_mm"] > tolerance:
            groups.append([])
        groups[-1].append(rec)
    planes = []
    for members in groups:
        lower = members[0]["coordinate_mm"]
        upper = members[-1]["coordinate_mm"]
        issues = []
        if len(members) > 1:
            issues.append("coincident_candidates")
        if upper - lower > tolerance:
            issues.append("tolerance_chain")
        planes.append({"center_mm": (lower + upper) / 2, "span_mm": upper - lower,
                       "members": members, "issues": issues})
    return planes


def interval(left, right, normal, reference, tolerance):
    before, after = left["members"], right["members"]
    gap = right["center_mm"] - left["center_mm"]
    # All members are preserved. At very high multiplicity avoid an unbounded
    # Cartesian expansion and withhold the lateral estimate explicitly.
    step = {"from_files": [x["file"] for x in before], "to_files": [x["file"] for x in after],
            "gap_mm": gap, "gap_range_mm": [after[0]["coordinate_mm"] - before[-1]["coordinate_mm"],
                                           after[-1]["coordinate_mm"] - before[0]["coordinate_mm"]],
            "min_shift_mm": None, "max_shift_mm": None, "issues": []}
    if reference is not None and any(abs(g - reference) > tolerance for g in step["gap_range_mm"]):
        step["issues"].append("spacing_mismatch")
    if len(before) * len(after) > PAIR_BUDGET:
        step["issues"].append("shift_pair_budget")
        return step
    min_shift = math.inf
    max_shift = -1
    for a, b in product(before, after):
        delta = [y - x for x, y in zip(a["patient_position_mm"], b["patient_position_mm"])]
        along = dot(delta, normal)
        residual = [x - along * axis for x, axis in zip(delta, normal)]
        shift = math.hypot(*residual)
        min_shift = min(min_shift, shift)
        if shift > max_shift:
            max_shift = shift
            step["max_shift_pair"] = [a["file"], b["file"]]
            step["max_shift_vector_mm"] = residual
    step["min_shift_mm"], step["max_shift_mm"] = min_shift, max_shift
    if max_shift > tolerance:
        step["issues"].append("in_plane_shift")
    return step


def affine_fit(planes, tolerance):
    """Index [column,row,k] to DICOM patient coordinates, checked at all corners."""
    if len(planes) < 2 or any(len(p["members"]) != 1 for p in planes):
        return {"available": False, "reason": "requires distinct ordered singleton planes"}
    records = [p["members"][0] for p in planes]
    first, last = records[0], records[-1]
    if any(r["shape"] != first["shape"] for r in records):
        return {"available": False, "reason": "varying dimensions"}
    origin = first["patient_position_mm"]
    step = [(end-start)/(len(records)-1) for start,end in zip(origin,last["patient_position_mm"])]
    def axes(record):
        dy,dx = record["pixel_spacing_mm"]
        return ([dx*v for v in record["row_axis"]], [dy*v for v in record["column_axis"]])
    x,y = axes(first)
    maximum = 0.
    witness = None
    height,width = first["shape"]
    for k,r in enumerate(records):
        actual_x,actual_y = axes(r)
        for i,j in ((0,0),(width-1,0),(0,height-1),(width-1,height-1)):
            residual = [origin[n]+k*step[n]-r["patient_position_mm"][n]
                        +i*(x[n]-actual_x[n])+j*(y[n]-actual_y[n]) for n in range(3)]
            error = math.hypot(*residual)
            if witness is None or error > maximum:
                maximum, witness = error, {"file":r["file"],"index":[i,j,k]}
    result = {"available":maximum <= tolerance, "max_corner_error_mm":maximum, "witness":witness}
    if result["available"]:
        result["column_row_slice_to_patient_mm"] = [[x[n],y[n],step[n],origin[n]] for n in range(3)] + [[0,0,0,1]]
    else:
        result["reason"] = "corner residual exceeds tolerance"
    return result


def audit_stack(group, records, options, colliding_uids):
    records = sorted(records, key=lambda r: (r["sop_uid"], r["file"]))
    ref = records[0]
    normal = unit(cross(ref["row_axis"], ref["column_axis"]))
    stack = {"study_uid": group[0], "series_uid": group[1], "frame_uid": group[2],
             "reference": ref["file"], "normal": normal, "issues": [], "planes": [],
             "intervals": [], "status": "review", "source_count": len(records)}
    if any(r.get("reader_warnings") for r in records):
        stack["issues"].append("reader_warning")
    if any(r["sop_uid"] in colliding_uids for r in records):
        stack["issues"].append("repeated_sop_uid")
    for r in records:
        r["axis_deviation_deg"] = [angle(ref[axis], r[axis]) for axis in ("row_axis", "column_axis")]
    if any(max(r["axis_deviation_deg"]) > options.angle_deg for r in records):
        stack["issues"].append("mixed_orientation")
        stack["files"] = records
        return stack
    if any(r["shape"] != ref["shape"] or any(abs(a-b) > options.mm for a, b in
           zip(r["pixel_spacing_mm"], ref["pixel_spacing_mm"])) for r in records):
        stack["issues"].append("grid_mismatch")
    planes = plane_groups(records, normal, options.mm)
    stack["planes"] = planes
    stack["affine_fit"] = affine_fit(planes, options.mm)
    if stack["affine_fit"].get("max_corner_error_mm", 0.) > options.mm:
        stack["issues"].append("affine_corner_mismatch")
    gaps = [b["center_mm"] - a["center_mm"] for a, b in pairwise(planes)]
    spacing = options.expected_mm if options.expected_mm is not None else (median(gaps) if gaps else None)
    stack["spacing_reference_mm"] = spacing
    stack["spacing_reference_source"] = "given" if options.expected_mm is not None else (
        "median_observed" if gaps else "none")
    stack["intervals"] = [interval(a, b, normal, spacing, options.mm) for a, b in pairwise(planes)]
    if len(planes) <= 1:
        stack["issues"].append("single_observed_plane")
        if len(records) == 1 and len(stack["issues"]) == 1:
            stack["status"] = "insufficient"
    elif not stack["issues"] and not any(p["issues"] for p in planes + stack["intervals"]):
        stack["status"] = "regular"
    return stack


def input_files(arguments, output):
    paths = set()
    for item in arguments:
        if item.is_dir():
            candidates = (p for p in item.rglob("*") if p.is_file() and p.resolve() != output)
            paths.update(p.resolve() for p in candidates)
        else:
            if item.resolve() == output:
                raise ValueError("output would overwrite an explicit input")
            paths.add(item.resolve())
    if not paths:
        raise ValueError("no input files found")
    return sorted(paths)


def display_path(path):
    return os.path.relpath(path) if path.is_relative_to(Path.cwd()) else str(path)


def inspect(paths, options):
    rejected = []
    groups = defaultdict(list)
    counts = Counter()
    for path in paths:
        label = display_path(path)
        try:
            group, record = read_geometry(path, label)
        except (OSError, ValueError, TypeError, IndexError, KeyError, OverflowError, EOFError,
                StructError, AttributeError, NotImplementedError, InvalidDicomError) as error:
            rejected.append({"file": label, "reason": str(error)})
            continue
        groups[group].append(record)
        counts[record["sop_uid"]] += 1
    collisions = {uid for uid, count in counts.items() if count > 1}
    stacks = [audit_stack(key, groups[key], options, collisions) for key in sorted(groups)]
    return {"format": FORMAT, "options": {"mm": options.mm, "angle_deg": options.angle_deg,
            "expected_mm": options.expected_mm}, "files_seen": len(paths), "rejected": rejected,
            "stacks": stacks, "status": "review" if rejected or any(s["status"] != "regular" for s in stacks)
            else "regular"}


def save_report(path, report):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            json.dump(report, handle, ensure_ascii=False, indent=2, allow_nan=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        except BaseException:
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="审核传统单帧 CT/MR 序列的空间几何。")
    parser.add_argument("inputs", nargs="+", type=Path, help="DICOM 文件或递归读取的目录")
    parser.add_argument("-o", "--output", required=True, type=Path, help="保存 JSON 报告")
    parser.add_argument("--mm", type=float, default=0.01, help="位置、层距及面内位移绝对容差 (mm)")
    parser.add_argument("--angle-deg", type=float, default=0.1, help="行列方向差容差 (度)")
    parser.add_argument("--expected-mm", type=float, help="预期层间距 (mm)，默认列出相邻间距并与中位数比较")
    options = parser.parse_args()
    if (not math.isfinite(options.mm) or options.mm < 0 or not 0 <= options.angle_deg < 90
            or (options.expected_mm is not None and (not math.isfinite(options.expected_mm) or options.expected_mm <= 0))):
        parser.error("invalid tolerance or expected spacing")
    output = options.output.resolve()
    try:
        if output.exists():
            try:
                with output.open(encoding="utf-8") as handle:
                    prior = json.load(handle)
            except (UnicodeError, ValueError):
                prior = None
            if not isinstance(prior, dict) or prior.get("format") != FORMAT:
                raise ValueError("destination is occupied by a different file")
        report = inspect(input_files(options.inputs, output), options)
        save_report(output, report)
    except (OSError, ValueError) as error:
        print(f"sliceplane: {error}", file=sys.stderr)
        return 2
    print(f"{report['status']} · {report['files_seen']} files · {len(report['stacks'])} stacks · "
          f"{len(report['rejected'])} rejected")
    for stack in report["stacks"]:
        counts = Counter(stack["issues"])
        for item in stack["planes"] + stack["intervals"]:
            counts.update(item["issues"])
        reasons = ", ".join(f"{key}×{count}" for key, count in sorted(counts.items()))
        print(f"{stack['series_uid']} / {stack['frame_uid']}  {stack['status']}  "
              f"{len(stack['planes'])} planes  {reasons}")
    for rejection in report["rejected"]:
        print(f"  {rejection['file']}  {rejection['reason']}")
    print(f"Report: {options.output}")
    return int(report["status"] != "regular")


if __name__ == "__main__":
    raise SystemExit(main())
