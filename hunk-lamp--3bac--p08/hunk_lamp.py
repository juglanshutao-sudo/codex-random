#!/usr/bin/env python3
"""Join the added side of a unified diff to LCOV line counters."""
import argparse
import hashlib
import json
from pathlib import Path
import posixpath
import re
import sys

STATES = ("covered", "uncovered", "uninstrumented", "absent")
HUNK = re.compile(r"@@ -([0-9]+)(?:,([0-9]+))? \+([0-9]+)(?:,([0-9]+))? @@(?: .*)?")
NO_NEWLINE = r"\ No newline at end of file"


class InputError(ValueError):
    """A diagnostic suitable for the CLI."""


def patch_error(index, message):
    return InputError(f"patch line {index + 1}: {message}")


def header_path(field, index):
    name = field.split("\t", 1)[0]
    if name.startswith('"'):
        if len(name) < 2 or not name.endswith('"'):
            raise patch_error(index, "unterminated quoted path")
        escaped = name[1:-1]
        data = bytearray()
        cursor = 0
        simple = {"a": 7, "b": 8, "t": 9, "n": 10, "v": 11, "f": 12, "r": 13,
                  "\\": 92, '"': 34}
        while cursor < len(escaped):
            c = escaped[cursor]
            cursor += 1
            if c != "\\":
                data.extend(c.encode("utf-8"))
                continue
            octal = re.match(r"[0-3][0-7]{2}", escaped[cursor:])
            if octal:
                data.append(int(octal[0], 8))
                cursor += 3
            elif cursor < len(escaped) and escaped[cursor] in simple:
                data.append(simple[escaped[cursor]])
                cursor += 1
            else:
                raise patch_error(index, "invalid quoted-path escape")
        try:
            name = data.decode("utf-8")
        except UnicodeError:
            raise patch_error(index, "quoted path is not UTF-8") from None
    if not name:
        raise patch_error(index, "empty path")
    return name


def paths(old, new, strip, index):
    if strip == "auto":
        has_prefixes = ((old == "/dev/null" or old.startswith("a/"))
                        and (new == "/dev/null" or new.startswith("b/")))
        count = int(has_prefixes)
    else:
        count = int(strip)

    def clean(name):
        if name == "/dev/null":
            return None
        parts = name.split("/")
        if len(parts) <= count or not parts[-1]:
            raise patch_error(index, f"cannot strip {count} components from {name!r}")
        return posixpath.normpath("/".join(parts[count:]))

    return clean(old), clean(new)


def parse_hunk(lines, index):
    match = HUNK.fullmatch(lines[index])
    if not match:
        raise patch_error(index, "expected a two-sided unified hunk header")
    old, olds, new, news = match.groups()
    old, new = int(old), int(new)
    olds, news = int(olds or "1"), int(news or "1")
    if (olds and not old) or (news and not new):
        raise patch_error(index, "nonempty ranges start at line 1 or later")
    start = index
    used_old = used_new = 0
    additions = []
    while used_old < olds or used_new < news:
        index += 1
        if index >= len(lines):
            raise patch_error(start, "truncated hunk")
        line = lines[index]
        if line == NO_NEWLINE and index > start + 1:
            continue
        kind = line[:1]
        if kind not in {" ", "+", "-"}:
            raise patch_error(index, f"incomplete hunk started on line {start + 1}")
        if kind == "+":
            additions.append((new + used_new, line[1:]))
        used_new += kind != "-"
        used_old += kind != "+"
        if used_new > news or used_old > olds:
            raise patch_error(index, "hunk exceeds its declared range")
    index += 1
    if index < len(lines) and lines[index] == NO_NEWLINE:
        index += 1
    return {"old_start": old, "old_count": olds, "new_start": new, "new_count": news,
            "lines": additions}, index


def complete_metadata_section(lines):
    """Check positive evidence that a Git section legitimately lacks text hunks."""
    if any(line.startswith("Binary files ") and line.endswith(" differ") for line in lines):
        return True
    fields = {}
    for line in lines:
        key, _, value = line.rpartition(" ")
        if line.startswith("index "):
            match = re.fullmatch(r"index ([0-9a-f]{4,64})\.\.([0-9a-f]{4,64})(?: [0-7]{6})?", line)
            if not match:
                return False
            old, new = match.groups()
            if old != new:
                empty = [f(b"blob 0\0").hexdigest() for f in (hashlib.sha1, hashlib.sha256)]
                if set(old) == {"0"} and any(h.startswith(new) for h in empty):
                    return any(item.startswith("new file mode ") for item in lines)
                if set(new) == {"0"} and any(h.startswith(old) for h in empty):
                    return any(item.startswith("deleted file mode ") for item in lines)
                return False
        else:
            fields[key] = value
    path_move = any(
        all(any(line.startswith(f"{action} {side} ") for line in lines) for side in ("from", "to"))
        for action in ("rename", "copy")
    )
    if "similarity index" in fields or path_move:
        return fields.get("similarity index") == "100%" and path_move
    return "old mode" in fields and "new mode" in fields


def parse_patch(lines, strip):
    files = []
    targets = set()
    metadata_sections = 0
    index = 0
    while index < len(lines):
        line = lines[index]
        if not line:
            index += 1
            continue
        if line.startswith("diff --git "):
            start = index
            index += 1
            while index < len(lines) and lines[index].startswith((
                    "index ", "old mode ", "new mode ", "new file mode ", "deleted file mode ",
                    "similarity index ", "dissimilarity index ", "rename from ", "rename to ",
                    "copy from ", "copy to ", "Binary files ")):
                index += 1
            if index >= len(lines) or not lines[index].startswith("--- "):
                if not complete_metadata_section(lines[start + 1:index]):
                    raise patch_error(start, "incomplete Git section: missing text hunks or binary summary")
                metadata_sections += 1
                continue
        if not lines[index].startswith("--- "):
            raise patch_error(index, "expected --- file header or diff --git section")
        if index + 1 >= len(lines) or not lines[index + 1].startswith("+++ "):
            raise patch_error(index, "missing +++ file header")
        old = header_path(lines[index][4:], index)
        new = header_path(lines[index + 1][4:], index + 1)
        old, new = paths(old, new, strip, index)
        if old is None and new is None:
            raise patch_error(index, "both paths are /dev/null")
        if new is not None:
            if new in targets:
                raise patch_error(index, f"duplicate destination {new!r} in patch")
            targets.add(new)
        index += 2
        hunks = []
        ends = (-1, -1)
        while index < len(lines) and lines[index].startswith("@@"):
            header = index
            hunk, index = parse_hunk(lines, index)
            starts = tuple(hunk[f"{side}_start"] - int(hunk[f"{side}_count"] != 0)
                           for side in ("old", "new"))
            if any(a < b for a, b in zip(starts, ends)):
                raise patch_error(header, "hunks overlap or are out of order")
            if (old is None and hunk["old_count"]) or (new is None and hunk["new_count"]):
                raise patch_error(header, "nonempty range on /dev/null side")
            ends = (starts[0] + hunk["old_count"], starts[1] + hunk["new_count"])
            hunks.append(hunk)
        if not hunks:
            raise patch_error(index - 1, "text file headers missing a hunk")
        files.append({"old_path": old, "new_path": new, "hunks": hunks})
    return files, metadata_sections


def canonical_source(path, root):
    path = posixpath.normpath(path)
    if root:
        prefix = posixpath.normpath(root).rstrip("/") + "/"
        if path.startswith(prefix):
            path = path[len(prefix):]
    return path


def parse_lcov(lines, root):
    records = {}
    versions = {}
    checksums = {}
    source = None
    seen = set()
    auxiliary = {"FN", "FNL", "FNA", "FNDA", "FNF", "FNH", "BRDA", "BRF",
                 "BRH", "MCDC", "MCF", "MCH", "LF", "LH"}
    for number, line in enumerate(lines, 1):
        def error(message):
            return InputError(f"LCOV line {number}: {message}")
        if not line.strip() or line.startswith("#"):
            continue
        key, sep, value = line.partition(":")
        if sep and key == "TN" and source is None:
            continue
        if sep and key in {"SF", "KF"}:
            if source is not None or not value:
                raise error("expected a nonempty source after the preceding record is closed")
            source = canonical_source(value, root)
            records.setdefault(source, {})
            seen.clear()
            continue
        if source is None:
            raise error("expected SF: before coverage data")
        if line == "end_of_record":
            source = None
        elif sep and key == "VER":
            if not value:
                raise error("empty version identifier")
            if versions.setdefault(source, value) != value:
                raise error(f"conflicting versions for {source!r}")
        elif sep and key == "DA":
            match = re.fullmatch(r"([0-9]+),([0-9]+)(?:,([^,]+))?", value)
            if not match or int(match[1]) < 1:
                raise error("expected DA:<positive line>,<nonnegative count>[,<checksum>]")
            coordinate, count = int(match[1]), int(match[2])
            if coordinate in seen:
                raise error(f"duplicate DA for line {coordinate} in one record")
            seen.add(coordinate)
            if match[3] and checksums.setdefault((source, coordinate), match[3]) != match[3]:
                raise error(f"conflicting checksums for {source!r} line {coordinate}")
            counts = records[source]
            counts[coordinate] = counts.get(coordinate, 0) + count
        elif not sep or key not in auxiliary:
            raise error(f"unexpected record {key!r}")
    if source is not None:
        raise InputError("LCOV: missing end_of_record")
    return records


def summarize(lines):
    counts = dict.fromkeys(STATES, 0)
    for line in lines:
        counts[line["state"]] += 1
    measured = counts["covered"] + counts["uncovered"]
    return {"changed": sum(counts.values()), **counts, "measured": measured,
            "coverage_percent": round(100 * counts["covered"] / measured, 2) if measured else None}


def report(files, skipped, records):
    changed = []
    for file in files:
        counters = records.get(file["new_path"])
        for hunk in file["hunks"]:
            entries = []
            for number, text in hunk["lines"]:
                hits = counters.get(number) if counters is not None else None
                if counters is None:
                    state = "absent"
                elif hits is None:
                    state = "uninstrumented"
                else:
                    state = "covered" if hits else "uncovered"
                entries.append({"line": number, "state": state, "hits": hits, "text": text})
            hunk["lines"] = entries
            hunk["summary"] = summarize(entries)
            changed.extend(entries)
    return {"schema": 1, "summary": summarize(changed), "metadata_only_sections": skipped, "files": files}


def printable(text):
    return "".join(ch if ch.isprintable() else repr(ch)[1:-1] for ch in text)


def render(result):
    s = result["summary"]
    pct = "n/a" if s["coverage_percent"] is None else f'{s["coverage_percent"]:g}%'
    out = [f'Changed lines: {s["changed"]}  |  Measured coverage: {s["covered"]}/{s["measured"]} ({pct})',
           "  ".join(f"{state}={s[state]}" for state in STATES)]
    if result["metadata_only_sections"]:
        out.append(f'Metadata/binary sections without text hunks: {result["metadata_only_sections"]}')
    for file in result["files"]:
        old, new = (printable(file[k] or "/dev/null") for k in ("old_path", "new_path"))
        out.append("\n" + (new if old == new else f"{old} -> {new}"))
        for h in file["hunks"]:
            out.append(f'@@ -{h["old_start"]},{h["old_count"]} +{h["new_start"]},{h["new_count"]} @@')
            if not h["lines"]:
                out.append("  (no added lines)")
            for row in h["lines"]:
                hits = "-" if row["hits"] is None else str(row["hits"])
                out.append(f'  {row["line"]:>5}  {row["state"]:<14} {hits:>5}  | {printable(row["text"])}')
    return "\n".join(out)


def read_lines(path):
    with path.open(encoding="utf-8", newline="\n") as stream:
        return [line[:-2] if line.endswith("\r\n") else line.removesuffix("\n") for line in stream]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("patch", type=Path, help="UTF-8 unified patch for one change set")
    parser.add_argument("trace", type=Path, help="LCOV from the new-side source revision")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--source-root", help="strip this directory prefix from matching LCOV paths")
    parser.add_argument("--strip", default="auto", metavar="N",
                        help="strip N patch path components (default: detect a/ and b/)")
    parser.add_argument("--fail-on", action="append", choices=STATES[1:], default=[],
                        help="exit 1 if the report includes this state (repeatable)")
    args = parser.parse_args()
    if args.strip != "auto" and not re.fullmatch(r"[0-9]+", args.strip):
        parser.error("--strip requires a nonnegative integer or auto")
    try:
        files, skipped = parse_patch(read_lines(args.patch), args.strip)
        result = report(files, skipped, parse_lcov(read_lines(args.trace), args.source_root))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"hunk-lamp: {exc}\n")
    print(json.dumps(result, ensure_ascii=True, indent=2) if args.format == "json" else render(result))
    return int(any(result["summary"][state] for state in args.fail_on))


if __name__ == "__main__":
    sys.exit(main())
