"""Reconcile a transcribed contact sheet with a read-only directory of scans."""
import argparse
import csv
import json
import os
import re
import stat
import sys
from collections import Counter, defaultdict
from pathlib import Path

EXTENSIONS = "tif,tiff,jpg,jpeg,png,dng,nef,cr2,arw"
DEFAULT_PATTERN = (r"(?:[^/]+/)*(?P<roll>[^/]+)__(?P<frame>[0-9]+[aA]?)"
                   r"(?:__v(?P<version>[0-9]+))?\.[^.\/]+")
FRAME = re.compile(r"([0-9]{1,9})([aA]?)")


def frame_id(value):
    match = FRAME.fullmatch(value.strip())
    if not match:
        raise ValueError(f"invalid frame {value!r} (expected 1–9 digits, optional A)")
    return str(int(match[1])) + match[2].upper()


def read_contact(path):
    expected = defaultdict(list)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        header = reader.fieldnames or []
        if not {"roll", "frame"} <= set(header) or len(header) != len(set(header)):
            raise ValueError("contact CSV requires unique column names including roll and frame")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"contact line {reader.line_num}: wrong number of fields")
            roll = row["roll"].strip()
            if not roll:
                raise ValueError(f"contact line {reader.line_num}: empty roll")
            try:
                frame = frame_id(row["frame"])
            except ValueError as error:
                raise ValueError(f"contact line {reader.line_num}: {error}") from error
            expected[roll, frame].append({"line": reader.line_num, "fields": row})
    if not expected:
        raise ValueError("contact CSV has no frame records")
    return expected


def raise_walk_error(error):
    raise error


def inspect_scans(folder, rule, extensions):
    if not folder.is_dir():
        raise ValueError(f"scan root is not a directory: {folder}")
    scans = defaultdict(list)
    exceptions = []
    ignored = Counter()
    for root, dirs, files in os.walk(folder, onerror=raise_walk_error):
        # Reports are UTF-8 interchange files; provide the exact bytes needed
        # to locate a legacy name before emitting any partial manifest.
        for entry in [*dirs, *files]:
            try:
                entry.encode("utf-8")
            except UnicodeEncodeError as error:
                rel = (Path(root) / entry).relative_to(folder)
                raise ValueError(f"non-UTF-8 filename, relative path bytes (hex): {os.fsencode(rel).hex()}") from error
        dirs.sort()
        for subdir in dirs[:]:
            if (Path(root) / subdir).is_symlink():
                dirs.remove(subdir)
                exceptions.append({"path": (Path(root) / subdir).relative_to(folder).as_posix(),
                                   "reason": "symlink_directory"})
        for name in sorted(files):
            file = Path(root) / name
            extension = file.suffix.lower().lstrip(".")
            rel = file.relative_to(folder).as_posix()
            if extension not in extensions:
                ignored[file.suffix.lower() or "(none)"] += 1
                continue
            info = file.lstat()
            if not stat.S_ISREG(info.st_mode):
                exceptions.append({"path": rel, "reason": "nonregular_scan"})
                continue
            match = rule.fullmatch(rel)
            if not match:
                exceptions.append({"path": rel, "reason": "unparsed_name"})
                continue
            groups = match.groupdict()
            roll = (groups["roll"] or "").strip()
            try:
                if not roll:
                    raise ValueError("empty roll group")
                frame = frame_id(groups["frame"] or "")
                rev = groups.get("version")
                if rev is not None and not re.fullmatch(r"[0-9]{1,9}", rev):
                    raise ValueError("version must be 1–9 digits")
                version = int(rev) if rev else 1
                if version < 1:
                    raise ValueError("version must be positive")
            except ValueError as error:
                exceptions.append({"path": rel, "reason": "invalid_identifier", "detail": str(error)})
                continue
            scans[roll, frame].append({"path": rel, "version": version, "bytes": info.st_size})
    return scans, sorted(exceptions, key=lambda x: x["path"]), dict(sorted(ignored.items()))


def audit(contact, directory, pattern=DEFAULT_PATTERN, extensions=EXTENSIONS):
    rule = re.compile(pattern)
    if not {"roll", "frame"} <= set(rule.groupindex):
        raise ValueError("filename rule requires named groups roll and frame")
    ext = {part.strip().lower().lstrip(".") for part in extensions.split(",")}
    if "" in ext:
        raise ValueError("extension list contains an empty entry")
    expected = read_contact(contact)
    scans, exceptions, ignored = inspect_scans(directory, rule, ext)
    rows = []
    counts = Counter()
    # Operator's contact-sheet order first, including all original positions;
    # unmatched scan groups last, in deterministic roll and frame order.
    extras = sorted(scans.keys() - expected.keys(),
                    key=lambda k: (k[0], int(k[1].rstrip("A")), k[1].endswith("A")))
    for key in [*expected, *extras]:
        refs = expected.get(key, [])
        files = sorted(scans.get(key, []), key=lambda s: (s["version"], s["path"]))
        issues = []
        if len(refs) > 1:
            issues.append("duplicate_contact")
        if not refs:
            issues.append("orphan_scan")
        if not files:
            issues.append("missing_scan")
        if any(not item["bytes"] for item in files):
            issues.append("empty_scan")
        versions = Counter(item["version"] for item in files)
        if any(v > 1 for v in versions.values()):
            issues.append("duplicate_version")
        status = "review" if issues else ("rescanned" if len(files) > 1 else "matched")
        counts[status] += 1
        rows.append({"roll": key[0], "frame": key[1], "status": status, "issues": issues,
                     "contact": refs, "scans": files,
                     "selected": None if issues else files[-1]["path"]})
    return {"schema": 1, "pattern": pattern, "extensions": sorted(ext), "frames": rows,
            "exceptions": exceptions, "ignored_extensions": ignored,
            "summary": {"contact_rows": sum(map(len, expected.values())),
                        "scan_candidates": sum(map(len, scans.values())) +
                        sum(x["reason"] != "symlink_directory" for x in exceptions),
                        "frame_groups": len(rows), "matched": counts["matched"],
                        "rescanned": counts["rescanned"], "review": counts["review"],
                        "exceptions": len(exceptions)}}


def report_csv(report, output):
    writer = csv.writer(output, lineterminator="\r\n")
    writer.writerow(["roll", "frame", "status", "issues", "selected", "contact_records_json",
                     "scan_records_json", "unassigned_path"])
    compact = lambda value: json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    for row in report["frames"]:
        writer.writerow([row["roll"], row["frame"], row["status"], "|".join(row["issues"]),
                         row["selected"], compact(row["contact"]), compact(row["scans"]), ""])
    for item in report["exceptions"]:
        writer.writerow(["", "", "review", item["reason"], "", "[]", "[]", item["path"]])


def handoff_csv(report, output):
    """Export exactly the unique usable scan chosen for each contact row."""
    writer = csv.writer(output, lineterminator="\r\n")
    writer.writerow(["roll", "frame", "source_line", "selected_scan", "version", "bytes"])
    for row in report["frames"]:
        if row["selected"] is None:
            continue
        selected = next(item for item in row["scans"] if item["path"] == row["selected"])
        writer.writerow([row["roll"], row["frame"], row["contact"][0]["line"],
                         selected["path"], selected["version"], selected["bytes"]])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contact", type=Path, help="UTF-8 CSV, columns roll,frame[,location,…]")
    parser.add_argument("scans", type=Path, help="root directory of scans (searched recursively)")
    parser.add_argument("--pattern", default=DEFAULT_PATTERN, help="Python regexp matching the entire relative POSIX path")
    parser.add_argument("--extensions", default=EXTENSIONS, help="comma-separated candidate file extensions")
    parser.add_argument("--format", choices=["json", "csv", "handoff"], default="json")
    parser.add_argument("--strict", action="store_true", help="exit 1 if any review item exists")
    args = parser.parse_args(argv)
    try:
        report = audit(args.contact, args.scans, args.pattern, args.extensions)
        if args.format == "handoff":
            handoff_csv(report, sys.stdout)
        elif args.format == "csv":
            report_csv(report, sys.stdout)
        else:
            json.dump(report, sys.stdout, indent=2, ensure_ascii=False)
            print()
        return int(args.strict and bool(report["summary"]["review"] or report["exceptions"]))
    except (OSError, ValueError, csv.Error, re.error) as error:
        print(f"plate-key: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
