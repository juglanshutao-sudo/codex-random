#!/usr/bin/env python3
"""Align printed proof swatches by ID and publish a CIEDE2000 QC report."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import shutil
import statistics
import sys
import tempfile

from cgats_chart import ILLUMINANTS, SIGNATURES, read_table
from colour_difference import delta_e_00


REQUIRED = ("patch_id", "L", "a", "b", "illuminant", "observer")
OPTIONAL_CONDITIONS = ("geometry", "backing", "measurement_mode", "polarization")
COLUMNS = ("patch_id", "status", "reference_L", "reference_a", "reference_b",
           "measured_L", "measured_a", "measured_b", "delta_L", "delta_a",
           "delta_b", "delta_e_00")


def load_chart(path):
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig")
    first_line = next((line.strip() for line in text.splitlines() if line.strip()), "")
    if first_line in SIGNATURES:
        try:
            headers, records, format_info = read_table(text)
        except ValueError as exc:
            raise ValueError(f"{path}: {exc}") from exc
    else:
        csv_rows = csv.reader(io.StringIO(text, newline=""), strict=True)
        headers = next(csv_rows, [])
        records = ((csv_rows.line_num, values) for values in csv_rows)
        format_info = {"format": "CSV"}
    if not set(REQUIRED).issubset(headers):
        raise ValueError(f"{path}: required columns: {', '.join(REQUIRED)}")
    if len(set(headers)) != len(headers) or "" in headers:
        raise ValueError(f"{path}: empty or duplicate column name")

    samples = {}
    first_lines = {}
    conditions = None
    for line_number, values in records:
        if not values:
            continue
        where = f"{path}:{line_number}"
        if len(values) != len(headers):
            raise ValueError(f"{where}: expected {len(headers)} columns, got {len(values)}")
        row = {key: value.strip() for key, value in zip(headers, values)}
        patch = row["patch_id"]
        if not patch or not patch.isprintable():
            raise ValueError(f"{where}: empty or non-printable patch_id")
        if patch in samples:
            raise ValueError(f"{where}: duplicate patch_id {patch!r} (first line {first_lines[patch]})")
        try:
            lab = tuple(float(row[key]) for key in ("L", "a", "b"))
        except ValueError as exc:
            raise ValueError(f"{where}: invalid CIELAB number for {patch!r}") from exc
        if not all(map(math.isfinite, lab)):
            raise ValueError(f"{where}: expected finite CIELAB values for {patch!r}")
        if not 0 <= lab[0] <= 100:
            raise ValueError(f"{where}: L must be within 0..100 for {patch!r}")
        illum = row["illuminant"].upper()
        observer = row["observer"]
        if illum not in ILLUMINANTS:
            raise ValueError(f"{where}: unsupported illuminant {illum!r}")
        if observer not in {"2", "10"}:
            raise ValueError(f"{where}: observer must be 2 or 10 degrees")
        current = {"illuminant": illum, "observer": observer}
        for field in OPTIONAL_CONDITIONS:
            if field in row:
                if not row[field]:
                    raise ValueError(f"{where}: empty conditions field {field}")
                current[field] = row[field].casefold()
        if conditions is not None and conditions != current:
            raise ValueError(f"{where}: mixed conditions within chart")
        conditions = current
        samples[patch] = lab
        first_lines[patch] = line_number
    if not samples:
        raise ValueError(f"{path}: empty chart")
    source = {"file": path.name, "sha256": hashlib.sha256(raw).hexdigest(), "patch_count": len(samples), **format_info}
    return samples, conditions, source


def compare(reference, measured, tolerance):
    patches = []
    distances = []
    counts = dict.fromkeys(("PASS", "FAIL", "MISSING", "EXTRA"), 0)
    for patch in dict.fromkeys((*reference, *measured)):
        target = reference.get(patch)
        actual = measured.get(patch)
        record = dict.fromkeys(COLUMNS)
        record["patch_id"] = patch
        for prefix, triple in (("reference", target), ("measured", actual)):
            if triple is not None:
                for axis, value in zip(("L", "a", "b"), triple):
                    record[f"{prefix}_{axis}"] = value
        if target is None:
            status = "EXTRA"
        elif actual is None:
            status = "MISSING"
        else:
            distance = delta_e_00(target, actual)
            if not math.isfinite(distance):
                raise ValueError(f"numerical range exceeded for {patch!r}")
            status = "PASS" if distance <= tolerance else "FAIL"
            record["delta_e_00"] = distance
            for axis, ref, sample in zip(("L", "a", "b"), target, actual):
                record[f"delta_{axis}"] = sample - ref
            distances.append((distance, patch))
        record["status"] = status
        counts[status] += 1
        patches.append(record)

    worst = max(distances, key=lambda pair: pair[0], default=(None, None))
    summary = {"counts": counts, "matched": len(distances),
               "mean_delta_e_00": statistics.fmean(d for d, _ in distances) if distances else None,
               "max_delta_e_00": worst[0], "worst_patch_id": worst[1]}
    return patches, summary


def save(report, destination):
    if destination.exists() or destination.is_symlink():
        raise ValueError(f"{destination}: output already exists, choose a new directory")
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".swatch-", dir=destination.parent))
    try:
        with (staging / "report.json").open("w", encoding="utf-8", newline="\n") as stream:
            json.dump(report, stream, ensure_ascii=False, allow_nan=False, indent=2)
            stream.write("\n")
        with (staging / "patches.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, COLUMNS)
            writer.writeheader()
            writer.writerows(report["patches"])
        staging.rename(destination)
    finally:
        if staging.exists():
            shutil.rmtree(staging)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("measured", type=Path)
    parser.add_argument("--tolerance", required=True, type=float, help="inclusive maximum delta E00")
    parser.add_argument("--out", type=Path, required=True, help="new report directory")
    args = parser.parse_args(argv)
    if not math.isfinite(args.tolerance) or args.tolerance < 0:
        parser.error("tolerance must be finite and non-negative")
    try:
        reference, conditions, ref_source = load_chart(args.reference)
        measured, actual_conditions, actual_source = load_chart(args.measured)
        if actual_conditions != conditions:
            raise ValueError(f"incompatible conditions: reference {conditions}, measured {actual_conditions}")
        rows, summary = compare(reference, measured, args.tolerance)
        counts = summary["counts"]
        verdict = "PASS" if counts["PASS"] == len(rows) else "FAIL"
        report = {"schema_version": 1, "verdict": verdict, "method": "CIEDE2000",
                  "parametric_factors": {"kL": 1, "kC": 1, "kH": 1},
                  "tolerance": args.tolerance, "conditions": conditions,
                  "sources": {"reference": ref_source, "measured": actual_source},
                  "summary": summary, "patches": rows}
        save(report, args.out)
    except (OSError, ValueError, csv.Error, ArithmeticError) as exc:
        print(f"QC input/output error (CSV/CGATS): {exc}", file=sys.stderr)
        return 2
    print(f"{verdict} | " + " ".join(f"{key}={count}" for key, count in counts.items()))
    print(f"report: {args.out / 'report.json'}")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
