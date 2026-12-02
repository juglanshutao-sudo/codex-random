"""Screen a Darwin Core occurrence extract against a local institution gazetteer."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import shutil
import tempfile
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

from spatial import EARTH_M, Site, SiteIndex

COORDS = ("decimalLatitude", "decimalLongitude")
RECORD_FIELDS = [
    "row", "occurrenceID", "gbifID", "catalogNumber", "scientificName", "locality",
    *COORDS, "geodeticDatum", "coordinateUncertaintyInMeters", "datum_policy", "uncertainty_state",
    "status", "reason", "nearest_id", "nearest_m", "match_count",
]
MATCH_FIELDS = [
    "row", "occurrenceID", "gbifID", "institutionID", "institutionName",
    "siteLatitude", "siteLongitude", "siteSource", "distance_m", "radius_m",
    "coordinateUncertaintyInMeters", "relation",
]
WGS = {"WGS84", "WGS1984", "EPSG:4326", "OGC:CRS84", "CRS84"}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


@contextmanager
def rows(path, required):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        first = stream.readline()
        delimiter = "\t" if "\t" in first else ","
        stream.seek(0)
        reader = csv.DictReader(stream, delimiter=delimiter, strict=True)
        header = reader.fieldnames or []
        if len(set(header)) != len(header) or "" in header or not set(required).issubset(header):
            raise ValueError(f"{path.name}: expected unique named columns including {', '.join(required)}")

        def checked():
            try:
                for row in reader:
                    if None in row or None in row.values():
                        raise ValueError(f"{path.name}: field count at physical line {reader.line_num}")
                    yield row
            except csv.Error as exc:
                raise ValueError(f"{path.name}: CSV syntax at physical line {reader.line_num}: {exc}") from exc

        yield header, checked()


NUMBER = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


def number(value):
    if not NUMBER.fullmatch(value.strip()):
        raise ValueError("expected decimal number")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("non-finite number")
    return result


def coordinates(row):
    lat, lon = (number(row[name]) for name in COORDS)
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("coordinates outside latitude/longitude range")
    return lat, lon


def datum(value):
    cleaned = "".join(value.upper().split())
    if not cleaned:
        return "assumed_WGS84"
    return "WGS84" if cleaned in WGS else "unsupported"


def read_sites(path):
    result = []
    seen = set()
    with rows(path, ["institutionID", "institutionName", *COORDS]) as (_, records):
        for i, row in enumerate(records, 1):
            key = row["institutionID"].strip()
            name = row["institutionName"].strip()
            if not key or key in seen or not name:
                raise ValueError(f"{path.name}: empty or duplicate site ID or empty site name at row {i}")
            if datum(row.get("geodeticDatum", "")) == "unsupported":
                raise ValueError(f"{path.name}: site {key}: unsupported geodeticDatum")
            try:
                lat, lon = coordinates(row)
            except ValueError as exc:
                raise ValueError(f"{path.name}: site {key}: invalid coordinates") from exc
            seen.add(key)
            result.append(Site(key, name, lat, lon, row.get("source", "")))
    return result


def uncertainty(value):
    if not value.strip():
        return "unknown", None
    try:
        metres = number(value)
        if metres > 0:
            return "known", metres
    except ValueError:
        pass
    return "invalid", None


def screening(record, i, index, radius):
    out = {key: record.get(key, "") for key in RECORD_FIELDS}
    out.update(row=i, match_count=0, nearest_id="", nearest_m="")
    out["datum_policy"] = datum(record.get("geodeticDatum", ""))
    unc = record.get("coordinateUncertaintyInMeters", "")
    out["uncertainty_state"], unc_m = uncertainty(unc)
    problems = []
    if not (out["occurrenceID"].strip() or out["gbifID"].strip()):
        problems.append("missing_id")
    if out["uncertainty_state"] == "invalid":
        problems.append("invalid_uncertainty")
    if out["datum_policy"] == "unsupported":
        problems.append("unsupported_datum")
    try:
        lat, lon = coordinates(record)
    except ValueError:
        problems.append("invalid_coordinates")
    if problems:
        out.update(status="input_review", reason="|".join(problems))
        return out, []

    nearest, candidates = index.query(lat, lon, radius + (unc_m or 0))
    out.update(nearest_id=nearest.site.id, nearest_m=nearest.metres, match_count=len(candidates))
    evidence = []
    for m in candidates:
        relation = "point_near" if m.metres <= radius else "uncertainty_overlap"
        evidence.append({
            "row": i, "occurrenceID": out["occurrenceID"], "gbifID": out["gbifID"],
            "institutionID": m.site.id, "institutionName": m.site.name, "siteLatitude": m.site.lat,
            "siteLongitude": m.site.lon, "siteSource": m.site.source, "distance_m": m.metres,
            "radius_m": radius, "coordinateUncertaintyInMeters": unc, "relation": relation,
        })
    if evidence:
        out.update(status="flagged" if nearest.metres <= radius else "overlap_review", reason=evidence[0]["relation"])
    elif unc_m is None:
        out.update(status="uncertainty_review", reason="outside_buffer_unknown_extent")
    else:
        out.update(status="clear", reason="separate_circles")
    return out, evidence


@contextmanager
def report(path, fields):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\r\n")
        writer.writeheader()
        yield writer


@contextmanager
def new_directory(output):
    if output.exists() or output.is_symlink():
        raise ValueError(f"output path already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".specimen-radius-", dir=output.parent))
    try:
        yield stage
        if output.exists() or output.is_symlink():
            raise ValueError(f"output path already exists: {output}")
        os.rename(stage, output)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def run(occurrences, institutions, output, radius):
    radius = float(radius)
    if not math.isfinite(radius) or radius < 0 or radius > math.pi * EARTH_M:
        raise ValueError("radius must be finite and between 0 and half Earth's circumference, in metres")
    if output.exists() or output.is_symlink():
        raise ValueError(f"output path already exists: {output}")
    source_hashes = {name: digest(path) for name, path in (("occurrences", occurrences), ("institutions", institutions))}
    sites = read_sites(institutions)
    index = SiteIndex(sites)
    counts = Counter()
    links = 0
    with new_directory(output) as stage:
        with (rows(occurrences, COORDS) as (header, records),
              report(stage / "records.csv", RECORD_FIELDS) as all_rows,
              report(stage / "review.csv", RECORD_FIELDS) as queue,
              report(stage / "matches.csv", MATCH_FIELDS) as match_rows):
            if not {"occurrenceID", "gbifID"}.intersection(header):
                raise ValueError("occurrences need an occurrenceID or gbifID column")
            for i, record in enumerate(records, 1):
                out, matches = screening(record, i, index, radius)
                counts[out["status"]] += 1
                links += len(matches)
                all_rows.writerow(out)
                if out["status"] != "clear":
                    queue.writerow(out)
                match_rows.writerows(matches)
        for name, path in (("occurrences", occurrences), ("institutions", institutions)):
            if digest(path) != source_hashes[name]:
                raise ValueError(f"{name} changed during the run")
        summary = {
            "format_version": 1, "model": "mean-radius sphere", "earth_radius_m": EARTH_M,
            "radius_m": radius, "source_sha256": source_hashes, "site_count": len(sites),
            "record_count": sum(counts.values()), "status_counts": dict(sorted(counts.items())),
            "review_count": sum(counts.values()) - counts["clear"], "match_count": links,
        }
        (stage / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("occurrences", type=Path, help="UTF-8 CSV or GBIF tab-delimited occurrence.txt")
    parser.add_argument("institutions", type=Path, help="UTF-8 CSV/TSV point gazetteer")
    parser.add_argument("output", type=Path, help="new directory for CSV reports and audit summary")
    parser.add_argument("--radius-m", type=number, default=100, help="institution screening radius in metres (default 100)")
    args = parser.parse_args()
    try:
        s = run(args.occurrences, args.institutions, args.output, args.radius_m)
    except (ValueError, OSError, csv.Error) as exc:
        parser.exit(2, f"screen: {exc}\n")
    print(f"{s['record_count']} records, {s['review_count']} for review, {s['match_count']} institution matches → {args.output}")


if __name__ == "__main__":
    main()
