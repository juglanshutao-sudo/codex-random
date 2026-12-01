#!/usr/bin/env python3
"""Reconcile a COCO panoptic training annotation file with its RGB masks."""
import argparse
import csv
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import sys

from PIL import Image

FIELDS = ("kind", "image_id", "file_name", "segment_id", "category_id", "issues",
          "declared_area", "pixel_area", "declared_bbox", "pixel_bbox",
          "witness_x", "witness_y", "detail")


def row(kind, image_id=None, name=None, segment_id=None, **values):
    return dict(kind=kind, image_id=image_id, file_name=name, segment_id=segment_id, **values)


def integer(value):
    return type(value) is int


def pixel_number(value):
    return integer(value) or (type(value) is float and math.isfinite(value) and value.is_integer())


def json_cell(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


@dataclass
class Region:
    area: int
    left: int
    top: int
    right: int
    bottom: int
    first_x: int

    def bbox(self):
        return [self.left, self.top, self.right - self.left + 1, self.bottom - self.top + 1]


def measure(png):
    regions = {}
    pixels = png.load()
    for y in range(png.height):
        for x in range(png.width):
            red, green, blue = pixels[x, y]
            sid = red | (green << 8) | (blue << 16)
            region = regions.get(sid)
            if region is None:
                regions[sid] = Region(1, x, y, x, y, x)
            else:
                region.area += 1
                region.left = min(region.left, x)
                region.right = max(region.right, x)
                region.bottom = y
    return regions


def unique_object(pairs):
    record = {}
    for key, value in pairs:
        if key in record:
            raise ValueError(f"duplicate JSON key: {key}")
        record[key] = value
    return record


def table(dataset, key):
    values = dataset.get(key)
    if not isinstance(values, list):
        raise ValueError(f"expected an array at {key}")
    return values


def index_by_id(records, field, kind):
    index, errors = {}, []
    for pos, record in enumerate(records):
        ident = record.get(field) if isinstance(record, dict) else None
        if not integer(ident):
            errors.append(row(kind, issues=f"invalid_{kind}_id", detail=f"{kind}[{pos}].{field}"))
        elif ident in index:
            errors.append(row(kind, issues=f"duplicate_{kind}_id", detail=f"{field}={ident} at index {pos}"))
        else:
            index[ident] = record
    return index, errors


def mask_path(root, name):
    if not isinstance(name, str) or not name or Path(name).is_absolute() or "\x00" in name:
        raise ValueError("expected a relative PNG filename")
    path = (root / name).resolve()
    if not path.is_relative_to(root):
        raise ValueError("mask resolves outside root")
    return path


def read_mask(path):
    with path.open("rb") as fp:
        header = fp.read(26)
        if (header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR"
                or header[24:26] != bytes((8, 2))):
            raise ValueError("expected an 8-bit truecolour RGB PNG (IHDR color type 2)")
        fp.seek(0)
        with Image.open(fp) as check:
            check.verify()
    with Image.open(path) as png:
        if png.mode != "RGB" or getattr(png, "n_frames", 1) != 1:
            raise ValueError("expected one RGB image")
        return png.size, measure(png)


def reconcile(iid, name, declared, measured, categories):
    indexed = {}
    for pos, segment in enumerate(declared):
        sid = segment.get("id") if isinstance(segment, dict) else None
        if not integer(sid) or not 0 <= sid < 2**24:
            yield row("segment", iid, name, issues="invalid_segment_id", detail=f"segments_info[{pos}]")
        elif sid in indexed:
            yield row("segment", iid, name, sid, issues="duplicate_segment_id", detail=f"segments_info[{pos}]")
        else:
            indexed[sid] = segment

    for sid in sorted(indexed.keys() | measured.keys()):
        region = measured.get(sid)
        item = indexed.get(sid)
        issues, values = [], {}
        if region:
            values.update(pixel_area=region.area, pixel_bbox=json_cell(region.bbox()),
                          witness_x=region.first_x, witness_y=region.top)
        if sid == 0:
            if item is not None:
                issues.append("declared_void")
            yield row("void", iid, name, 0, issues="|".join(issues), **values)
            continue

        if item is None:
            issues.append("png_only")
        else:
            cat = item.get("category_id")
            values["category_id"] = json_cell(cat)
            if not integer(cat) or cat not in categories:
                issues.append("unknown_category")
            if not integer(item.get("iscrowd")) or item["iscrowd"] not in (0, 1):
                issues.append("invalid_iscrowd")
            if not region:
                issues.append("json_only")
            area, bbox = item.get("area"), item.get("bbox")
            values.update(declared_area=json_cell(area), declared_bbox=json_cell(bbox))
            if not pixel_number(area) or area <= 0:
                issues.append("invalid_area")
            elif region and region.area != area:
                issues.append("area_mismatch")
            if (not isinstance(bbox, list) or len(bbox) != 4 or not all(pixel_number(v) for v in bbox)
                    or min(bbox[:2]) < 0 or min(bbox[2:]) < 1):
                issues.append("invalid_bbox")
            elif region and region.bbox() != bbox:
                issues.append("bbox_mismatch")
        yield row("segment", iid, name, sid, issues="|".join(issues), **values)


def audit(dataset, root, inventory=False):
    if not isinstance(dataset, dict):
        raise ValueError("expected a JSON object")
    images, errors = index_by_id(table(dataset, "images"), "id", "image")
    yield from errors
    categories, errors = index_by_id(table(dataset, "categories"), "id", "category")
    yield from errors
    annotations, errors = index_by_id(table(dataset, "annotations"), "image_id", "annotation")
    yield from errors
    if not images:
        yield row("dataset", issues="empty_image_table")
    referenced = {}
    inventory_names = set()
    for iid in sorted(images.keys() | annotations.keys()):
        annotation = annotations.get(iid)
        if annotation is None:
            yield row("image", iid, issues="missing_annotation")
            continue
        name = annotation.get("file_name")
        image = images.get(iid)
        if image is None:
            yield row("image", iid, name, issues="unknown_image")
        try:
            path = mask_path(root, name)
        except (ValueError, OSError, RuntimeError) as exc:
            yield row("image", iid, name, issues="invalid_mask_path", detail=str(exc))
            continue
        if path in referenced:
            yield row("image", iid, name, issues="reused_mask_file", detail=f"also used by image {referenced[path]}")
        referenced[path] = iid
        inventory_names.add(Path(os.path.normpath(name)))
        try:
            shape, measured = read_mask(path)
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
            yield row("image", iid, name, issues="unreadable_mask", detail=str(exc))
            continue
        if image is not None:
            expected = [image.get("width"), image.get("height")]
            if not all(integer(d) and d > 0 for d in expected) or list(shape) != expected:
                yield row("image", iid, name, issues="dimension_mismatch",
                          detail=f"declared={json_cell(expected)} pixels={json_cell(shape)}")
        declared = annotation.get("segments_info")
        if not isinstance(declared, list):
            yield row("image", iid, name, issues="invalid_segments_info")
            continue
        yield from reconcile(iid, name, declared, measured, categories)
    if inventory:
        for path in sorted(root.rglob("*")):
            if path.suffix.lower() == ".png" and (path.is_file() or path.is_symlink()) and path.relative_to(root) not in inventory_names:
                yield row("file", name=str(path.relative_to(root)), issues="unreferenced_png")


SUMMARY_FIELDS = ("image_id", "file_name", "audit_rows", "pixels", "void_pixels", "issue_rows",
                  "issue_counts", "first_pixel_issue")


def image_summaries(records):
    """Produce a compact handoff for triage; retain dataset and loose-file diagnostics."""
    groups = {}
    for record in records:
        key = (record.get("image_id"), record.get("file_name"))
        if key not in groups:
            groups[key] = dict(image_id=key[0], file_name=key[1], audit_rows=0, pixels=0,
                               void_pixels=0, issue_rows=0, issue_counts={}, first_pixel_issue="")
        group = groups[key]
        group["audit_rows"] += 1
        area = record.get("pixel_area", 0)
        group["pixels"] += area
        if record["kind"] == "void":
            group["void_pixels"] += area
        if record.get("issues"):
            group["issue_rows"] += 1
            counts = group["issue_counts"]
            for issue in record["issues"].split("|"):
                counts[issue] = counts.get(issue, 0) + 1
            if not group["first_pixel_issue"] and "witness_x" in record:
                group["first_pixel_issue"] = json_cell(dict(segment_id=record["segment_id"],
                    x=record["witness_x"], y=record["witness_y"]))
    for group in groups.values():
        group["issue_counts"] = json_cell(group["issue_counts"])
        yield group


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("annotation_json", type=Path, help="COCO panoptic training/validation JSON")
    parser.add_argument("mask_directory", type=Path, help="root containing annotation.file_name PNGs")
    parser.add_argument("--inventory", action="store_true", help="also list PNGs outside the supplied manifest")
    parser.add_argument("--image-summary", action="store_true", help="one triage row per image/file with issue counts and a first pixel witness")
    args = parser.parse_args()
    try:
        root = args.mask_directory.resolve(strict=True)
        if not root.is_dir():
            raise ValueError("mask_directory must be a directory")
        with args.annotation_json.open(encoding="utf-8") as fp:
            dataset = json.load(fp, object_pairs_hook=unique_object)
        writer = csv.DictWriter(sys.stdout, fieldnames=SUMMARY_FIELDS if args.image_summary else FIELDS, lineterminator="\n")
        writer.writeheader()
        rows = bad = 0
        records = audit(dataset, root, args.inventory)
        for record in (image_summaries(records) if args.image_summary else records):
            rows += 1
            bad += bool(record.get("issues") or record.get("issue_rows"))
            writer.writerow(record)
        sys.stdout.flush()
    except (OSError, ValueError, RuntimeError) as exc:
        # After a buffered write error, prevent a second failing flush at exit.
        if isinstance(exc, OSError):
            with open(os.devnull, "wb") as sink:
                os.dup2(sink.fileno(), sys.stdout.fileno())
        print(f"audit error: {exc}", file=sys.stderr)
        return 2
    print(f"rows={rows} rows_with_issues={bad}", file=sys.stderr)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
